import json
from groq import Groq, BadRequestError
from groq import Groq
from dotenv import load_dotenv
load_dotenv()

client = Groq()
MODEL = "openai/gpt-oss-20b"
FILE = "jobs.json"
MAX_LEN = 100
STATUSES = ["saved", "applied", "interview", "offer", "rejected"]


# ---------- Your data functions ----------
def load_jobs():
    try:
        with open(FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_jobs(jobs):
    with open(FILE, "w") as f:
        json.dump(jobs, f, indent=2)


def list_jobs(status="all"):
    jobs = load_jobs()
    if status and status.lower() != "all":
        jobs = [j for j in jobs if j["status"] == status.lower()]
    return jobs


def add_job(title, company, status="saved"):
    bad = {"", "unknown", "n/a", "na", "none", "tbd", "job", "position", "role"}
    if title.strip().lower() in bad or company.strip().lower() in bad:
        return {"added": False, "reason": "A real job title and company are required."}
    if status.lower() not in STATUSES:
        return {"error": f"Invalid status. Use one of: {', '.join(STATUSES)}"}
    if len(title) > MAX_LEN or len(company) > MAX_LEN:
        return {"error": "Title or company is too long."}
    jobs = load_jobs()
    for j in jobs:
        if (
            j["title"].lower() == title.lower()
            and j["company"].lower() == company.lower()
        ):
            return {"added": False, "reason": "This job is already in the tracker."}
    jobs.append({"title": title, "company": company, "status": status.lower()})
    save_jobs(jobs)
    return {"added": True, "total_jobs": len(jobs)}


def update_status(company, status):
    if status.lower() not in STATUSES:
        return {"error": f"Invalid status. Use one of: {', '.join(STATUSES)}"}
    jobs = load_jobs()
    count = 0
    for j in jobs:
        if j["company"].lower() == company.lower():
            j["status"] = status.lower()
            count += 1
    save_jobs(jobs)
    return {"updated": count}


FUNCTIONS = {
    "list_jobs": list_jobs,
    "add_job": add_job,
    "update_status": update_status,
}

# ---------- What the model gets to read ----------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_jobs",
            "description": "Show the user's tracked jobs. Use status 'all' to show every job.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": STATUSES + ["all"],
                        "description": "Filter by status, or 'all' to show every job",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_job",
            "description": "Add a new job to the tracker.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Job title"},
                    "company": {"type": "string", "description": "Company name"},
                    "status": {"type": "string", "enum": STATUSES,
                               "description": "Defaults to saved"},
                },
                "required": ["title", "company"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_status",
            "description": "Change the status of the jobs at a company.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company": {"type": "string", "description": "Company name"},
                    "status": {"type": "string", "enum": STATUSES,
                               "description": "The new status"},
                },
                "required": ["company", "status"],
            },
        },
    },
]

SYSTEM = (
    "You are a job-search assistant. Use the tools to read or change the "
    "user's job list. Never invent jobs. If a tool returns nothing, say so."
)


# ---------- The agent loop ----------
def respond(messages):
    for step in range(5):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, max_tokens=1000
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            print("Assistant:", msg.content)
            messages.append({"role": "assistant", "content": msg.content or ""})
            return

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
            args = json.loads(tc.function.arguments)
            print(f"  [tool] {tc.function.name}({args})")
            result = FUNCTIONS[tc.function.name](**args)
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
            )

    print("Assistant: Stopped, too many steps.")


# ---------- The chat ----------
def chat():
    messages = [{"role": "system", "content": SYSTEM}]
    print("Job tracker ready. Type 'quit' to exit.")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue
        messages.append({"role": "user", "content": question})
        try:
            respond(messages)
        except BadRequestError as e:
            print("Assistant: Sorry, that request failed. Try rephrasing.")
            print("  (details:", e.message, ")")


if __name__ == "__main__":
    chat()