import os
import uuid
import json
from typing import Dict, Any

from src.config import settings
from src.core.audit_logger import AuditLogger
from src.core.model_factory import ModelFactory

from src.processing.pdf_loader import load_pdf
from src.processing.chunking import chunk_docs

from src.rag.embedder import get_embedder
from src.rag.vector_store import get_store
from src.rag.indexer import index_documents
from src.rag.retriever import retrieve
from src.rag.prompts import GEN_SYSTEM, VERIFY_SYSTEM, build_context

def load_policy_text() -> str:
    with open("data/policies/loan_policy.txt", "r", encoding="utf-8") as f:
        return f.read()

class RAGPipeline:
    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(settings.AUDIT_LOG_PATH), exist_ok=True)

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set and configured")

        self.audit = AuditLogger(settings.AUDIT_LOG_PATH)
        self.factory = ModelFactory()

        self.embedder = get_embedder()
        self.store = get_store(self.embedder)


    def ingest_pdf(self, customer_nic: str, file_path: str, filename: str) -> Dict[str, Any]:
        docs = load_pdf(file_path, customer_nic, filename)
        if not docs:
            raise ValueError(f"Nothing found extractable in: {filename}. OCR fallback might needed.")

        chunks = chunk_docs(docs)
        if not chunks:
            raise ValueError(f"No Chunking were produced for the: {filename}.")

        res = index_documents(self.store, customer_nic, chunks)
        return {
            "filename": filename,
            "pages_with_text": len(docs),
            "chunks_indexed": res["chunks_indexed"],
        }

    def _openai_generate(self, system: str, user: str) -> str:
        client = self.factory.openai_client()
        model = self.factory.openai_model_name()

        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0,
        )
        return resp.choices[0].message.content.strip()

    def query(self, customer_nic: str, question: str, top_k: int | None = None) -> Dict[str, Any]:
        trace_id = uuid.uuid4().hex
        k = top_k or settings.TOP_K

        evidence = retrieve(self.store, customer_nic, question, k)

        self.audit.log("retrieval", trace_id, {
            "customer_nic": customer_nic,
            "question": question,
            "top_k": k,
            "retrieved": [{"chunk_id": e["chunk_id"], "score": e["score"], "page": e["page"]} for e in evidence],
        })

        if not evidence:
            self.audit.log("decision", trace_id, {"status": "no_evidence"})
            return {
                "trace_id": trace_id,
                "answer": "NOT FOUND. No evidence retrieved for this applicant_id. Ingest documents first.",
                "llm": {"provider": "none", "model": "none"},
                "verification": {"verdict": "SKIP", "fixes": ["No evidence retrieved."]},
                "evidence": [],
            }
        
        
        upper_text = "\n".join([e["text"].upper() for e in evidence])

        def first_chunk_with(term: str) -> str | None:
            for e in evidence:
                if term in e["text"].upper():
                    return e["chunk_id"]
            return None

        # implementation of guardrails
        # If the document mentioned has UNDER REVIEW we need to force REVIEW it
        if "ELIGIBILITY STATUS: UNDER REVIEW" in upper_text:
            cid = first_chunk_with("ELIGIBILITY STATUS")
            forced = (
                "Decision: REVIEW\n"
                "Reasons:\n"
                f"- In customer document it states eligibility is UNDER REVIEW [{cid}]\n"
                "Missing Documents:\n"
                "- NOT FOUND (Customer has submitted documents; review is required due to risk profile.)\n"
                "Summary: Application requires manual assessment as per document status."
            )
            self.audit.log("decision", trace_id, {
                "provider": "rule",
                "model": "n/a",
                "rule": "doc_status_under_review",
                "answer_preview": forced[:400],
            })
            return {
                "trace_id": trace_id,
                "answer": forced,
                "llm": {"provider": "rule", "model": "n/a"},
                "verification": {"verdict": "PASS", "fixes": []},
                "evidence": evidence,
            }

        # If document mentioned has REJECT we need to force REJECT it
        if "ELIGIBILITY STATUS: REJECT" in upper_text or "ELIGIBILITY STATUS: REJECTED" in upper_text:
            cid = first_chunk_with("ELIGIBILITY STATUS")
            forced = (
                "Decision: REJECT\n"
                "Reasons:\n"
                f"- In customer document it states eligibility is REJECTED [{cid}]\n"
                "Missing Documents:\n"
                "- NOT FOUND (Customer has submitted documents; review is required due to risk profile.)\n"
                "Summary: Rejected as per document status."
            )
            self.audit.log("decision", trace_id, {
                "provider": "rule",
                "model": "n/a",
                "rule": "doc_status_reject",
                "answer_preview": forced[:400],
            })
            return {
                "trace_id": trace_id,
                "answer": forced,
                "llm": {"provider": "rule", "model": "n/a"},
                "verification": {"verdict": "PASS", "fixes": []},
                "evidence": evidence,
            }

        policy = load_policy_text()
        context = f"POLICY:\n{policy}\n\nEVIDENCE:\n{build_context(evidence)}"

        # first we are generating the desicion
        gen_user = f"QUESTION:\n{question}\n\nCONTEXT:\n{context}\n\nAnswer following the rules."
        draft = self._openai_generate(GEN_SYSTEM, gen_user)

        # verifying with the chain of verfication prompting mechanism this will reduce the hallucination problem.
        verify_user = f"CONTEXT:\n{context}\n\nDRAFT ANSWER:\n{draft}\n\nReturn JSON verdict."
        verify_raw = self._openai_generate(VERIFY_SYSTEM, verify_user)

        # Parse verifier JSON safely to get it as the output from the verifier
        verdict = {"verdict": "UNKNOWN", "fixes": ["Verifier output could not be parsed."]}
        try:
            verdict = json.loads(verify_raw)
            if "verdict" not in verdict:
                verdict = {"verdict": "UNKNOWN", "fixes": ["Verifier JSON missing 'verdict'."]}
        except Exception:
            pass

        final_answer = draft

        # if the verdict was failed we can make the verfyier to write the reasons
        if verdict.get("verdict") == "FAIL":
            fix_user = (
                f"QUESTION:\n{question}\n\nCONTEXT:\n{context}\n\n"
                f"Your previous answer had unsupported claims:\n{verdict.get('fixes')}\n\n"
                "Rewrite the answer to strictly comply:\n"
                "- Remove unsupported claims\n"
                "- Keep citations for every claim\n"
                "- If evidence is insufficient: Decision must be REVIEW + list missing documents\n"
                "Return the exact format required."
            )

            final_answer = self._openai_generate(GEN_SYSTEM, fix_user)

            verify_user = f"CONTEXT:\n{context}\n\nDRAFT ANSWER:\n{final_answer}\n\nReturn JSON verdict."
            verify_raw = self._openai_generate(VERIFY_SYSTEM, verify_user)

            try:
                verdict = json.loads(verify_raw)
            except json.JSONDecodeError:
                verdict = {"verdict": "UNKNOWN", "fixes": ["Verifier JSON could not be parsed after fix-pass."]}

            self.audit.log("verification_after_fix", trace_id, verdict)

        self.audit.log("decision", trace_id, {
            "provider": "openai",
            "model": self.factory.openai_model_name(),
            "verification": verdict,
            "answer_preview": final_answer[:400],
        })

        return {
            "trace_id": trace_id,
            "answer": final_answer,
            "llm": {"provider": "openai", "model": self.factory.openai_model_name()},
            "verification": verdict,
            "evidence": evidence,
        }

