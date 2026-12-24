from groq import Groq
from dotenv import load_dotenv
load_dotenv()
client = Groq()

stream = client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[{"role": "user", "content": "Explain RAG in detail with an example."}],
    max_tokens=1000,
    stream=True,
)

for chunk in stream:
    text = chunk.choices[0].delta.content
    if text:
        print(text, end="", flush=True)

print()