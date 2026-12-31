import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.set_page_config(page_title="Job Search Agent", page_icon="🧭")
st.title("Job Search Agent")

if "session_id" not in st.session_state:
    st.session_state.session_id = None
    st.session_state.history = []
    st.session_state.pending = None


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
        st.session_state.history.append(("user", prompt))
        with st.spinner("Thinking..."):
            data = call("/chat", {"session_id": st.session_state.session_id,
                                  "message": prompt})
        if data:
            handle(data)
        st.rerun()