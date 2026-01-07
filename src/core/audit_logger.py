import json
import os
from datetime import datetime
from typing import Any, Dict

class AuditLogger:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(self, event: str, trace_id: str, data: Dict[str, Any]):
        record = {
            "ts": datetime.utcnow().isoformat() + "Z", 
            "event": event,
            "trace_id": trace_id,
            "data": data,
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

