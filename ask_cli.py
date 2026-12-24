import sys
import time
from groq import Groq, RateLimitError, APIConnectionError, APIStatusError
from dotenv import load_dotenv
load_dotenv()

client = Groq(max_retries=0, timeout=30)

def ask(question):
    stream = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": question}],
        max_tokens=1000,
        stream=True,
    )
    for chunk in stream:
        text = chunk.choices[0].delta.content
        if text:
            print(text, end="", flush=True)
    print()

def ask_with_retry(question, max_attempts=4):
    for attempt in range(1, max_attempts + 1):
        try:
            ask(question)
            return
        except (RateLimitError, APIConnectionError) as e:
            if attempt == max_attempts:
                print(f"Failed after {max_attempts} attempts: {e}")
                return
            wait = 2 ** (attempt - 1)
            print(f"{type(e).__name__}. Retrying in {wait}s...")
            time.sleep(wait)
        except APIStatusError as e:
            print(f"API error {e.status_code}: {e.message}")
            return

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python ask_cli.py "your question"')
    else:
        ask_with_retry(" ".join(sys.argv[1:]))