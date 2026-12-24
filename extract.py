import csv
import time
from datetime import datetime
from groq import Groq
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv
load_dotenv()

client = Groq()
MODEL = "openai/gpt-oss-20b"


class JobPosting(BaseModel):
    title: str
    company: str
    skills: list[str]
    remote: bool
    experience_years: int | None = None


TEXT = """
Acme Corp is hiring a Backend Engineer. You will build APIs in Python
and FastAPI, work with PostgreSQL and Docker, and deploy on AWS.
This is a fully remote position.
"""


def log_usage(usage, seconds):
    with open("usage_log.csv", "a", newline="") as f:
        csv.writer(f).writerow([
            datetime.now().isoformat(),
            MODEL,
            usage.prompt_tokens,
            usage.completion_tokens,
            usage.total_tokens,
            round(seconds, 2),
        ])


def extract(text):
    start = time.time()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Extract data from the job posting. Reply with JSON only, "
                    "using exactly these keys: title (string), company (string), "
                    "skills (list of strings), remote (true or false)."
                    "experience_years (integer, minimum years required, or null if not stated)."
                ),
            },
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        max_tokens=1000,
    )
    log_usage(response.usage, time.time() - start)

    raw = response.choices[0].message.content
    try:
        return JobPosting.model_validate_json(raw)
    except ValidationError as e:
        print("Model returned invalid data:", e)
        return None


if __name__ == "__main__":
    job = extract(TEXT)
    if job:
        print(job.title, "at", job.company)
        print("Skills:", ", ".join(job.skills))
        print("Remote:", job.remote)
        print("Experience (years):", job.experience_years)