import json
import sys
from groq import Groq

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


FUNCTIONS = {"search_jobs": search_jobs}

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
    }
]


def run(question):
    messages = [{"role": "user", "content": question}]

    first = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOLS, max_tokens=1000
    )
    msg = first.choices[0].message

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

    final = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOLS, max_tokens=1000
    )
    print(final.choices[0].message.content)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python tools_demo.py "your question"')
    else:
        run(" ".join(sys.argv[1:]))