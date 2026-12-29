import json
import time
import uuid

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from groq import BadRequestError, RateLimitError
from pydantic import BaseModel, Field

import agent
import job_tracker
from tracing import Trace

app = FastAPI(title="Job Agent API")
SESSIONS = {}
MAX_STEPS = 8


class ChatIn(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=1, max_length=1000)


class ApproveIn(BaseModel):
    session_id: str
    approved: bool


def pick_model(question):
    if hasattr(agent, "pick_model"):
        return agent.pick_model(question)
    return agent.MODEL


def parse_args(tc):
    try:
        args = json.loads(tc.function.arguments or "{}")
    except json.JSONDecodeError:
        args = {}
    return {k: v for k, v in args.items() if k.strip()}


def execute(name, args):
    if name not in agent.FUNCTIONS:
        return {"error": f"Unknown tool {name}"}
    try:
        return agent.FUNCTIONS[name](**args)
    except Exception as e:
        return {"error": str(e)}


def run_tool(s, tc, name, args):
    t0 = time.time()
    result = execute(name, args)
    s["trace"].add("tool_call", time.time() - t0, name=name, args=args,
                   result=str(result)[:100])
    s["messages"].append(
        {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
    )
    s["queue"].pop(0)


def deny_tool(s, tc, name, args):
    s["trace"].add("tool_denied", name=name, args=args)
    s["messages"].append(
        {"role": "tool", "tool_call_id": tc.id,
         "content": json.dumps({"error": "The user denied this action."})}
    )
    s["queue"].pop(0)


def process_queue(s):
    while s["queue"]:
        tc = s["queue"][0]
        name = tc.function.name
        args = parse_args(tc)
        if name in agent.RISKY:
            return {"type": "approval", "action": {"tool": name, "args": args}}
        run_tool(s, tc, name, args)
    return None


def run(s):
    while True:
        waiting = process_queue(s)
        if waiting:
            return waiting

        if s["steps"] >= MAX_STEPS:
            s["trace"].finish("(stopped: too many steps)")
            return {"type": "answer", "text": "Stopped: too many steps."}
        s["steps"] += 1

        t0 = time.time()
        response = agent.client.chat.completions.create(
            model=s["model"], messages=s["messages"], tools=agent.TOOLS, max_tokens=1500
        )
        msg = response.choices[0].message
        s["trace"].tokens += response.usage.total_tokens
        s["trace"].add("model_call", time.time() - t0,
                       tokens=response.usage.total_tokens,
                       tools_requested=[tc.function.name for tc in (msg.tool_calls or [])])

        if not msg.tool_calls:
            s["messages"].append({"role": "assistant", "content": msg.content or ""})
            s["trace"].finish(msg.content)
            return {"type": "answer", "text": msg.content or ""}

        s["messages"].append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name,
                                     "arguments": tc.function.arguments},
                    }
                    for tc in msg.tool_calls
                ],
            }
        )
        s["queue"] = list(msg.tool_calls)


def safe_run(s):
    try:
        return run(s)
    except (RateLimitError, BadRequestError) as e:
        del s["messages"][s["checkpoint"]:]
        s["queue"] = []
        if isinstance(e, RateLimitError):
            raise HTTPException(429, "The model is rate limited. Wait a minute and try again.")
        raise HTTPException(502, "The model sent an invalid request. Try rephrasing.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/jobs")
def jobs():
    return job_tracker.load_jobs()


@app.post("/chat")
def chat(body: ChatIn):
    sid = body.session_id or uuid.uuid4().hex[:8]
    s = SESSIONS.get(sid)
    if s is None:
        s = SESSIONS[sid] = {
            "messages": [{"role": "system", "content": agent.SYSTEM}],
            "queue": [],
        }
    if s["queue"]:
        raise HTTPException(409, "Approve or deny the pending action first.")

    s["checkpoint"] = len(s["messages"])
    s["messages"].append({"role": "user", "content": body.message})
    s["steps"] = 0
    s["model"] = pick_model(body.message)
    s["trace"] = Trace(body.message)
    return {"session_id": sid, **safe_run(s)}


@app.post("/approve")
def approve(body: ApproveIn):
    s = SESSIONS.get(body.session_id)
    if s is None or not s["queue"]:
        raise HTTPException(404, "Nothing is waiting for approval.")

    tc = s["queue"][0]
    name = tc.function.name
    args = parse_args(tc)
    if body.approved:
        run_tool(s, tc, name, args)
    else:
        deny_tool(s, tc, name, args)
    return {"session_id": body.session_id, **safe_run(s)}