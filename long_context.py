import sys
from pathlib import Path
from groq import Groq
from dotenv import load_dotenv
load_dotenv()

client = Groq()
MODEL = "openai/gpt-oss-20b"


def load_all(folder="docs"):
    parts = []
    for path in Path(folder).glob("*.txt"):
        parts.append(f"[{path.name}]\n{path.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)


def answer(question):
    docs = load_all()
    system = (
        "Answer using only the documents below. If the answer is not in them, "
        "say you don't know. Mention which file the answer came from.\n\n"
        "DOCUMENTS:\n" + docs
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
        max_tokens=1500,
    )
    print(response.choices[0].message.content)
    print("\nTokens used:", response.usage.total_tokens)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python long_context.py "your question"')
    else:
        answer(" ".join(sys.argv[1:]))