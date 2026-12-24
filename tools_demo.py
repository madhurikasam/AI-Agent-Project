import json
import sys
from groq import Groq
from dotenv import load_dotenv
load_dotenv()
client = Groq()
MODEL = "openai/gpt-oss-20b"

# A tiny fake "database"
JOBS = [
    {"title": "Backend Engineer", "company": "Acme", "skills": ["python", "fastapi", "docker"]},
    {"title": "ML Engineer", "company": "Globex", "skills": ["python", "pytorch", "aws"]},
    {"title": "Frontend Developer", "company": "Initech", "skills": ["javascript", "react"]},
]


def search_jobs(skill):
    return [j for j in JOBS if skill.lower() in j["skills"]]

def get_job_details(company):
    return [j for j in JOBS if j["company"].lower() == company.lower()]

FUNCTIONS = {"search_jobs": search_jobs, "get_job_details": get_job_details}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_jobs",
            "description": "Find jobs that require a given skill.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill": {"type": "string", "description": "A skill, e.g. python"}
                },
                "required": ["skill"],
            },
        },
    },
        {
        "type": "function",
        "function": {
            "name": "get_job_details",
            "description": "Get the open jobs at one specific company.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company": {"type": "string", "description": "Company name, e.g. Acme"}
                },
                "required": ["company"],
            },
        },
    }
]


def run(question):
    messages = [{"role": "user", "content": question}]

    for step in range(5):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, max_tokens=1000
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            print(msg.content)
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
            print(f"[tool call] {tc.function.name}({args})")
            result = FUNCTIONS[tc.function.name](**args)
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
            )

    print("Stopped: too many steps.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python tools_demo.py "your question"')
    else:
        run(" ".join(sys.argv[1:]))