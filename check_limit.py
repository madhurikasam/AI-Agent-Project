from dotenv import load_dotenv
load_dotenv()

from groq import Groq, RateLimitError

try:
    Groq(max_retries=0).chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": "Hi"}],
        max_tokens=5,
    )
    print("OK: the limit has reset")
except RateLimitError as e:
    print(e.message)