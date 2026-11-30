# AI Agent Journey

Learning to build AI agents, week by week, using Python and the Groq API.

## Setup
pip install groq pydantic
$env:GROQ_API_KEY="your-key"

## Week 1: API basics
- `ask.py`: first LLM API call
- `stream.py`: streaming responses
- `ask_cli.py`: command-line assistant with streaming, retries with exponential backoff, and error handling

Run: `python ask_cli.py "your question"`

## Week 2: Structured output
- `extract.py`: turns a job posting into validated JSON using a Pydantic schema, and logs token usage to `usage_log.csv`

Run: `python extract.py`

## Week 3: Tool use
- `tools_demo.py`: the model calls two Python functions and uses an agent loop to chain tool calls

Run: `python tools_demo.py "Which jobs need Python or AWS?"`

## Week 4: Chat assistant over your own data
- `job_tracker.py`: chat assistant that manages a job-search list using tool use, with conversation memory and an agent loop

Run: `python job_tracker.py`