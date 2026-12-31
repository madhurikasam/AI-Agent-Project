import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
PASSWORD = os.getenv("APP_PASSWORD")
MAX_MESSAGES = int(os.getenv("MAX_MESSAGES", "15"))
DAILY_CAP = int(os.getenv("DAILY_CAP", "60"))

st.set_page_config(page_title="Job Search Agent", page_icon="🧭")
st.title("Job Search Agent")


@st.cache_resource
def shared_usage():
    return {"count": 0}


if PASSWORD and not st.session_state.get("ok"):
    entered = st.text_input("Access password", type="password")
    if entered:
        if entered == PASSWORD:
            st.session_state.ok = True
            st.rerun()
        else:
            st.error("Wrong password.")
    st.stop()

if "session_id" not in st.session_state:
    st.session_state.session_id = None
    st.session_state.history = []
    st.session_state.pending = None
    st.session_state.sent = 0


def call(path, payload):
    try:
        r = requests.post(f"{API}{path}", json=payload, timeout=120)
    except requests.ConnectionError:
        st.error("Cannot reach the server. Is it running?")
        return None
    if r.status_code != 200:
        st.error(r.json().get("detail", "Something went wrong."))
        return None
    return r.json()


def handle(data):
    st.session_state.session_id = data["session_id"]
    if data["type"] == "approval":
        st.session_state.pending = data["action"]
    else:
        st.session_state.pending = None
        st.session_state.history.append(("assistant", data["text"]))


with st.sidebar:
    st.header("Your tracker")
    try:
        jobs = requests.get(f"{API}/jobs", timeout=10).json()
        if jobs:
            st.dataframe(jobs, hide_index=True)
        else:
            st.write("No jobs yet.")
    except requests.RequestException:
        st.write("Server not reachable.")
    if st.button("New conversation"):
        st.session_state.session_id = None
        st.session_state.history = []
        st.session_state.pending = None
        st.rerun()

for role, text in st.session_state.history:
    st.chat_message(role).write(text)

pending = st.session_state.pending
if pending:
    st.warning(f"The agent wants to run: **{pending['tool']}** with {pending['args']}")
    col1, col2 = st.columns(2)
    choice = None
    if col1.button("Approve"):
        choice = True
    if col2.button("Deny"):
        choice = False
    if choice is not None:
        with st.spinner("Working..."):
            data = call("/approve", {"session_id": st.session_state.session_id,
                                     "approved": choice})
        if data:
            handle(data)
        st.rerun()
else:
    prompt = st.chat_input("Ask about your jobs or documents")
    if prompt:
        usage = shared_usage()
        if st.session_state.sent >= MAX_MESSAGES or usage["count"] >= DAILY_CAP:
            st.error("Demo limit reached. Please try again later.")
        else:
            st.session_state.sent += 1
            usage["count"] += 1
            st.session_state.history.append(("user", prompt))
            with st.spinner("Thinking..."):
                data = call("/chat", {"session_id": st.session_state.session_id,
                                      "message": prompt})
            if data:
                handle(data)
            st.rerun()