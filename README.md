# AI Agent Journey

Learning to build AI agents, week by week.

## Week 1
- `ask.py`: first LLM API call
- `stream.py`: streaming responses
- `ask_cli.py`: command-line assistant with streaming, retries with exponential backoff, and error handling

## Run it
pip install groq
$env:GROQ_API_KEY="your-key"
python ask_cli.py "your question"