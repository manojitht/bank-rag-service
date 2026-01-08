## Run
1) Install:
pip install -r requirements.txt

2) Start API:
fastapi dev src/main.py

3) Open Swagger:
http://127.0.0.1:8000/docs

## Endpoints
- POST /ingest: customer_nic + files[] (PDF)
- POST /query: customer_nic + question + optional top_k

Audit logs:
logs/audit.jsonl

