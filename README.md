# AI Agent Journey

Learning to build AI agents, week by week, using Python and the Groq API.

## Setup
pip install groq pydantic fastembed numpy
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

## Week 5: RAG
- `rag.py`: answers questions about documents using embeddings and vector search, with retrieval limited to a file when the question names it

Run: `python rag.py "How well does my resume match job2?"`

## Week 6: RAG vs long context
- `long_context.py`: answers the same questions by sending the full text of all documents to the model

Run: `python long_context.py "How well does my resume match job2?"`

Findings:
- RAG missed details that were in the resume (GitHub, Postman) because it only saw a few chunks.
- Long context gave a more complete answer (3,764 tokens), but it also made one unsupported claim, so important claims still need checking.
- For a few small documents, long context is simpler and better. RAG pays off with large collections of documents.

## Week 7: Agent with approval
- `agent.py`: job-search agent that plans, reads documents, manages the tracker, and asks for approval before making changes

Run: `python agent.py`