from typing import List
import fitz
from langchain_core.documents import Document

def load_pdf(file_path: str, customer_nic: str, filename: str) -> List[Document]:
    doc = fitz.open(file_path)
    out: List[Document] = []

    for i in range(len(doc)):
        page = doc.load_page(i)
        text = (page.get_text("text") or "").strip()
        if not text:
            continue

        out.append(
            Document(
                page_content=text,
                metadata={
                    "customer_nic": customer_nic,
                    "filename": filename,
                    "page": i + 1,
                }
            )
        )
    return out