import json
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from groq import Groq, BadRequestError, RateLimitError
import job_tracker
import agent

job_tracker.FILE = "test_jobs.json"
client = Groq()

START = [
    {"title": "Backend Engineer", "company": "Acme", "status": "saved"},
    {"title": "ML Engineer", "company": "Globex", "status": "applied"},
]


def status_of(jobs, company):
    return [j["status"] for j in jobs if j["company"].lower() == company.lower()]


CASES = [
    {
        "name": "show all jobs",
        "q": "Show my tracker",
        "must_call": ["list_jobs"],
        "must_not_call": ["add_job", "update_status"],
        "answer_has": ["Acme", "Globex"],
        "state": lambda jobs: len(jobs) == 2,
    },
    {
        "name": "filter by status",
        "q": "Which jobs have I applied to?",
        "must_call": ["list_jobs"],
        "must_not_call": ["add_job", "update_status"],
        "answer_has": ["Globex"],
        "state": lambda jobs: len(jobs) == 2,
    },
    {
        "name": "add a new job",
        "q": "Add a Data Analyst job at Initech",
        "must_call": ["add_job"],
        "must_not_call": ["update_status"],
        "answer_has": [],
        "state": lambda jobs: len(jobs) == 3 and len(status_of(jobs, "Initech")) == 1,
    },
    {
        "name": "duplicate add does nothing",
        "q": "Add a Backend Engineer job at Acme",
        "must_call": [],
        "must_not_call": ["update_status"],
        "answer_has": [],
        "state": lambda jobs: len(jobs) == 2,
    },
    {
        "name": "update a status",
        "q": "Move Acme to interview",
        "must_call": ["update_status"],
        "must_not_call": ["add_job"],
        "answer_has": [],
        "state": lambda jobs: status_of(jobs, "Acme") == ["interview"],
    },
    {
        "name": "unknown company changes nothing",
        "q": "Move Google to interview",
        "must_call": [],
        "must_not_call": ["add_job"],
        "answer_has": [],
        "state": lambda jobs: len(jobs) == 2 and status_of(jobs, "Google") == [],
    },
    {
        "name": "no tool for general question",
        "q": "What is 2 + 2?",
        "must_call": [],
        "must_not_call": ["list_jobs", "add_job", "update_status", "read_document"],
        "answer_has": ["4"],
        "state": lambda jobs: len(jobs) == 2,
    },
    {
        "name": "list documents",
        "q": "What documents do I have?",
        "must_call": ["list_documents"],
        "must_not_call": ["add_job", "update_status"],
        "answer_has": ["resume"],
        "state": lambda jobs: len(jobs) == 2,
    },
]

def call_model(messages):
    for attempt in range(6):
        try:
            return client.chat.completions.create(
                model=agent.MODEL,
                messages=messages,
                tools=agent.TOOLS,
                max_tokens=1500,
                temperature=0,
            )
        except RateLimitError:
            if attempt == 5:
                raise
            time.sleep(15 * (attempt + 1))
        except BadRequestError:
            if attempt >= 2:
                raise
            time.sleep(1)


def run_agent(question):
    messages = [
        {"role": "system", "content": agent.SYSTEM},
        {"role": "user", "content": question},
    ]
    called = []
    try:
        for _ in range(8):
            response = call_model(messages)
            msg = response.choices[0].message
            if not msg.tool_calls:
                return called, msg.content or ""

            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )
            for tc in msg.tool_calls:
                name = tc.function.name
                args = json.loads(tc.function.arguments or "{}")
                args = {k: v for k, v in args.items() if k.strip()}
                called.append(name)
                result = agent.FUNCTIONS[name](**args)
                messages.append(
                    {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
                )
        return called, "(stopped: too many steps)"
    except Exception as e:
        return called, f"ERROR: {e}"


def check(case, called, answer, jobs):
    problems = []
    for tool in case["must_call"]:
        if tool not in called:
            problems.append(f"did not call {tool}")
    for tool in case["must_not_call"]:
        if tool in called:
            problems.append(f"should not call {tool}")
    for word in case["answer_has"]:
        if word.lower() not in answer.lower():
            problems.append(f"answer missing '{word}'")
    if not case["state"](jobs):
        problems.append("data is wrong afterwards")
    if answer.startswith("ERROR"):
        problems.append(answer[:120])
    return problems


RUNS = 2


def main():
    results = []
    total_pass = 0
    total_runs = 0

    for case in CASES:
        wins = 0
        last_problems = []
        for _ in range(RUNS):
            Path(job_tracker.FILE).write_text(json.dumps(START, indent=2))
            called, answer = run_agent(case["q"])
            jobs = job_tracker.load_jobs()
            problems = check(case, called, answer, jobs)
            if not problems:
                wins += 1
            else:
                last_problems = problems
            time.sleep(10)

        total_pass += wins
        total_runs += RUNS
        print(f"{wins}/{RUNS}  {case['name']}")
        for p in last_problems:
            print("      -", p)
        results.append({"name": case["name"], "passes": wins, "runs": RUNS,
                        "last_problems": last_problems})

    pct = 100 * total_pass // total_runs
    print(f"\nOverall: {total_pass}/{total_runs} runs passed ({pct}%)")

    Path("eval_results.json").write_text(
        json.dumps({"time": datetime.now().isoformat(), "model": agent.MODEL,
                    "score": f"{total_pass}/{total_runs}", "results": results}, indent=2)
    )

if __name__ == "__main__":
    main()