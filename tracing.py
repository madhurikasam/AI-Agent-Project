import json
import time
import uuid
from datetime import datetime

LOG_FILE = "traces.jsonl"


class Trace:
    def __init__(self, question):
        self.id = uuid.uuid4().hex[:8]
        self.start = time.time()
        self.question = question
        self.events = []
        self.tokens = 0

    def add(self, kind, seconds=0.0, **data):
        self.events.append({"kind": kind, "seconds": round(seconds, 2), **data})

    def finish(self, answer):
        record = {
            "id": self.id,
            "time": datetime.now().isoformat(timespec="seconds"),
            "question": self.question,
            "answer": (answer or "")[:300],
            "total_seconds": round(time.time() - self.start, 2),
            "total_tokens": self.tokens,
            "events": self.events,
        }
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        print(f"  [trace {self.id}] {record['total_seconds']}s, "
              f"{self.tokens} tokens, {len(self.events)} steps")