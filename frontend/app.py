import os
import requests
import streamlit as st

BASE_URL = os.getenv("KMS_API_URL", "http://127.0.0.1:8000").rstrip("/")
st.set_page_config(page_title="Knowledge Assistant", page_icon="📚", layout="wide")
state = st.session_state
state.setdefault("token", None)
state.setdefault("session_id", None)
state.setdefault("messages", [])


def api(method, path, **kwargs):
    headers = {"Authorization": f"Bearer {state.token}"} if state.token else {}
    try:
        response = requests.request(method, BASE_URL + path, headers=headers,
                                    timeout=(5, 120), **kwargs)
        if response.status_code == 401 and state.token:
            state.clear()
            st.rerun()
        if not response.ok:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            if isinstance(detail, list):
                detail = " ".join(item["msg"] for item in detail)
            st.error(detail or f"Request failed ({response.status_code})")
            return None
        return response.json()
    except (requests.RequestException, ValueError):
        st.error("Could not read the backend response. Check FastAPI.")
        return None


# Login and registration
if not state.token:
    st.title("Knowledge Management System")
    login, register = st.tabs(["Login", "Register"])
    with login:
        with st.form("login"):
            name = st.text_input("Username", key="login_name")
            password = st.text_input("Password", type="password", key="login_pwd")
            if st.form_submit_button("Login"):
                result = api("POST", "/auth/token", data={"username": name, "password": password})
                if result:
                    state.token = result["access_token"]
                    st.rerun()

    with register:
        orgs = {o["organization_id"]: o["name"] for o in api("GET", "/organizations/list") or []}
        if orgs:
            with st.form("register"):
                name = st.text_input("Username", key="reg_name")
                email = st.text_input("Email")
                password = st.text_input("Password", type="password", key="reg_pwd")
                org = st.selectbox("Organization", list(orgs), format_func=orgs.get)
                if st.form_submit_button("Register"):
                    result = api("POST", "/auth/register", json={
                        "username": name, "email": email, "password": password,
                        "organization_id": org
                    })
                    if result:
                        st.success("Registered. Wait for your admin to approve your request.")
        else:
            st.info("No organizations available.")
    st.stop()

user = api("GET", "/auth/me")
if st.sidebar.button("Logout"):
    state.clear()
    st.rerun()
if not user or not user.get("organization_id"):
    st.warning("An active organization membership is required.")
    st.stop()

owner = (user["username"], user["organization_id"])
if state.get("owner") != owner:
    state.owner = owner
    state.messages = []
    state.session_id = None
    state.upload = None
    state.polling = False

admin = user["role"] == "admin"
orgs = api("GET", "/organizations/list") or []
organization = next((o["name"] for o in orgs if o["organization_id"] == owner[1]), "My organization")


@st.fragment(run_every=3 if state.polling else None)
def upload_status():
    doc = state.upload
    if state.polling:
        latest = api("GET", "/documents/" + doc["document_id"])
        if not latest:
            state.polling = False
            st.rerun()
        state.upload = doc = latest
        if doc["status"] in ("completed", "failed"):
            state.polling = False
            st.rerun()
    st.caption(doc["filename"])
    if doc["status"] == "completed":
        st.success("Ready to chat")
        st.caption(f"Chunks: {doc.get('chunks', 0)} · Vectors: {doc.get('vectors', 0)}")
    elif doc["status"] == "failed":
        st.error("Processing failed. Check the worker logs.")
    elif state.polling:
        st.info(doc["status"].capitalize())
    elif st.button("Retry status check"):
        state.polling = True
        st.rerun()


with st.sidebar:
    st.header("📚 KMS")
    st.text(user["username"])
    st.caption(f"{organization} · {user['role']}")
    if st.button("＋ New Chat", use_container_width=True):
        state.session_id = None
        state.messages = []
        st.rerun()

    with st.expander("Upload PDF"):
        pdf = st.file_uploader("Select a PDF", type=["pdf"])
        if st.button("Upload", disabled=not pdf or state.polling):
            with st.spinner("Uploading..."):
                result = api("POST", "/upload/", files={
                    "file": (pdf.name, pdf.getvalue(), "application/pdf")
                })
            if result:
                state.upload = result
                state.polling = True
                st.rerun()
    if state.upload:
        upload_status()

    with st.expander("Organization documents"):
        st.button("Refresh documents")
        docs = api("GET", "/documents/")
        if docs == []:
            st.caption("No documents yet.")
        for doc in docs or []:
            uid = doc["document_id"]
            path = f"/documents/{uid}"
            st.text(doc["filename"])
            st.caption(f"{doc['status']} · {doc.get('chunks', 0)} chunks · {uid[:8]}")
            if admin and doc["status"] in ("completed", "failed"):
                if st.checkbox("Delete for everyone in this organization", key="confirm_" + uid):
                    if st.button("Confirm deletion", key="delete_" + uid):
                        if api("DELETE", path):
                            if state.upload and state.upload["document_id"] == uid:
                                state.upload = None
                                state.polling = False
                            st.rerun()
            st.divider()

    if admin:
        with st.expander("Membership requests"):
            st.button("Refresh requests")
            pending = api("GET", "/organizations/requests")
            if pending == []:
                st.caption("No pending requests.")
            for member in pending or []:
                name = member["username"]
                st.text(name)
                st.caption(member["email"])
                for col, action in zip(st.columns(2), ["approve", "reject"]):
                    if col.button(action.title(), key=action + "_" + name):
                        if api("POST", "/organizations/respond",
                               json={"username": name, "action": action}):
                            st.rerun()

    st.subheader("Conversation history")
    sessions = api("GET", "/chat/conversations")
    if sessions == []:
        st.caption("Your conversations will appear here.")
    for chat in sessions or []:
        sid = chat["session_id"]
        label = chat["title"][:55] or "Untitled chat"
        if st.button(label, key="chat_" + sid, help=sid,
                     type="primary" if sid == state.session_id else "secondary"):
            history = api("GET", "/chat/conversations/messages", params={"session_id": sid})
            if history is not None:
                state.session_id = sid
                state.messages = history
                st.rerun()


# Main chat
st.title("Knowledge Assistant")
st.caption(f"Ask questions about documents in {organization}.")
for message in state.messages:
    role = "user" if message["role"] == "user" else "assistant"
    with st.chat_message(role):
        if role == "user":
            st.text(message["content"])
        else:
            st.write(message["content"])
        if message.get("sources"):
            with st.expander("View sources"):
                for source in message["sources"]:
                    st.text(source["text"])
                    st.divider()

question = st.chat_input("Ask about your documents...")
if question:
    with st.chat_message("user"):
        st.text(question)
    with st.spinner("Thinking..."):
        result = api("POST", "/chat/", json={
            "question": question, "session_id": state.session_id
        })
    if result:
        state.session_id = result["session_id"]
        state.messages.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": result["answer"],
             "sources": result.get("sources", [])}
        ])
        st.rerun()
