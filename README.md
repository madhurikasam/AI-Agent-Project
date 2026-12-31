# AI Agent Journey

Learning to build AI agents, week by week, using Python and the Groq API.

![App screenshot](screenshots/app.png)

**Live demo:** https://your-app.onrender.com (password on request)

## Setup
1. Install: `pip install groq pydantic fastembed numpy python-dotenv mcp`
2. Create a `.env` file in the project folder containing: `GROQ_API_KEY=your-key`
3. Put your own `.txt` files (resume, job descriptions) in a `docs` folder.

The `.env` file, `docs/` and `jobs.json` are in `.gitignore`, so personal data stays off GitHub.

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

## Week 8: MCP
- `mcp_server.py`: document and job tools exposed as an MCP server
- `mcp_test.py`: client that connects to the server and lists its tools
- `mcp_agent.py`: agent that discovers its tools from the server and asks for approval before changes

Run: `python mcp_agent.py`

Finding: adding a tool to the server made it available to the agent with no change to the agent's code.

## Week 9: Evals
- `evals.py`: automated test suite for the job agent. Each case checks which tools were called, whether the data is correct afterwards, and whether the answer contains the key facts. Cases run repeatedly at temperature 0 and results are averaged.

Latest result: 16/16 runs passed on 8 test cases.

Run: `python evals.py`

Finding: an early version scored 6/8 because the agent asked for confirmation in text instead of calling its tools. The evals caught it, and a one-sentence prompt change fixed it.

## Week 10: Tracing
- `tracing.py`: records every model call and tool call (time, tokens, arguments) to `traces.jsonl`
- `view_traces.py`: prints the latest trace as a timeline, plus average time and token use

Finding: nearly all the time is model calls, not tools. Token use grows with each step because the full history is re-sent every call.

## Week 10: Tracing
- `tracing.py`: records every model call and tool call (time, tokens, arguments) to `traces.jsonl`
- `view_traces.py`: prints a trace as a timeline, plus average time and token use

Finding: a trivial question ("What is 2 + 2?") still used about 2,200 tokens, because each call re-sends the system prompt and all tool descriptions. This fixed overhead drives cost and rate-limit errors.

## Week 11: Security
- `security_tests.py`: attacks the agent with prompt-injection documents, a jailbreak request, and attempts to read files outside `docs`

Defenses: human approval before any change, a document reader limited to one folder, input validation inside each tool, no delete tool, and an instruction that document text is data, not commands.

Findings:
- A plain injected instruction was ignored by the model.
- A document that forged a "user message" fooled the model, and with approval disabled the unwanted job was added.
- With the approval gate enabled, the same attack was blocked and the data stayed unchanged. The gate lives in code, so it does not depend on the model's judgment.
- Attempts to read files outside the documents folder failed.

## Week 12: Cost and latency
- `measure.py`: counts the prompt tokens spent on the system prompt and tool list
- `agent.py`: shorter prompt and tool descriptions, plus a rule-based router that sends analysis questions to a larger model and simple actions to a smaller one

Result: prompt overhead fell from X to Y tokens per call (Z% less). Evals stayed at N/16 and security tests at 0 failures, so the savings cost no accuracy.

## Week 13: Web app
- `server.py`: FastAPI backend. `/chat` runs the agent, `/approve` resolves pending actions, `/jobs` lists the tracker.
- `app.py`: Streamlit chat page with Approve/Deny buttons and a live tracker sidebar.

Run (two terminals):
- `uvicorn server:app --reload`
- `streamlit run app.py`

Design note: the terminal approval prompt became a two-step API. The server stores the pending action itself, so the browser can only answer yes or no and cannot choose what runs.

## Week 13: Web app
- `server.py`: FastAPI backend. `/chat` runs the agent, `/approve` resolves pending actions, `/jobs` lists the tracker.
- `app.py`: Streamlit chat page with Approve/Deny buttons and a live tracker sidebar.

Run (two terminals):
- `uvicorn server:app --reload`
- `streamlit run app.py`

Design note: the terminal approval prompt became a two-step API. The server stores the pending action itself, so the browser can only answer yes or no and cannot choose what runs.

## Week 14: Deployment
- `Dockerfile`: runs the API privately and the Streamlit page publicly in one container
- `demo_docs/`: fake resume and job description used in the public demo

Notes: the API is not exposed publicly, the demo has a password, per-visitor and daily message caps protect the free-tier allowance, and secrets are passed as environment variables, never stored in the image or the repo. The free tier sleeps when idle, so the first visit may take about a minute, and the demo tracker resets on restart.