import json
from pathlib import Path

lines = Path("traces.jsonl").read_text(encoding="utf-8").strip().splitlines()
traces = [json.loads(line) for line in lines]

last = traces[-1]
print(f"Trace {last['id']}: {last['question']}")
print(f"Total: {last['total_seconds']}s, {last['total_tokens']} tokens\n")
for i, e in enumerate(last["events"], 1):
    detail = {k: v for k, v in e.items() if k not in ("kind", "seconds")}
    print(f"{i}. {e['kind']:<12} {e['seconds']:>5}s  {detail}")

print(f"\nAll traces: {len(traces)}")
print("Average seconds:", round(sum(t["total_seconds"] for t in traces) / len(traces), 2))
print("Average tokens:", sum(t["total_tokens"] for t in traces) // len(traces))
slowest = max(traces, key=lambda t: t["total_seconds"])
print("Slowest:", slowest["question"], f"({slowest['total_seconds']}s)")