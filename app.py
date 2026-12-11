"""Streamlit entry point: a compact RBO Cinema Guide chat, sized to sit in a popup."""
import base64
import os
from pathlib import Path

import streamlit as st

import service
import chat_storage

ASSETS = Path(__file__).parent / "assets"
BOT_AVATAR = str(ASSETS / "bot.png")
USER_AVATAR = str(ASSETS / "user.png")

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="centered",
                   initial_sidebar_state="collapsed")

api_key = os.environ.get("ZHIPU_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("ZHIPU_API_KEY")
    except FileNotFoundError:
        api_key = None

# ---- Session state
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = chat_storage.create_session()
if "history" not in st.session_state:
    saved = chat_storage.load_session(st.session_state.current_session_id)
    st.session_state.history = saved["messages"] if saved else []
if "trace" not in st.session_state:
    st.session_state.trace = []

WELCOME = """Hi, I'm the RBO Cinema Guide, an AI assistant that recommends productions showing in cinemas \
and finds screenings near you. I can't book tickets, but I'll link you to the cinema.

Try asking:
- Which production suits me? (first ballet, family outing, opera...)
- How long is it, or how does it differ from another?
- Where can I watch it? (your town, date and group size)"""


def b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


BG = b64(ASSETS / "chat_bg.svg")
BOT_B64 = b64(BOT_AVATAR)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@500;600&display=swap');
:root{--ink:#000;--paper:#fff;--grey:#f2f1ef;--red:#c8102e;
      --serif:'Lora',Georgia,serif;--sans:'Inter',Helvetica,Arial,sans-serif}

/* Strip Streamlit chrome so the page reads as one small chat panel */
#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{display:none !important}
.stApp{background:var(--paper)}
html,body,.stApp{font-family:var(--sans);color:var(--ink)}

/* Panel width: under half of a desktop screen */
[data-testid="stMainBlockContainer"],.block-container{
  max-width:440px !important;padding:0 0 5.5rem 0 !important;gap:0 !important}
[data-testid="stBottomBlockContainer"]{
  max-width:440px !important;padding:.7rem .9rem .9rem !important;background:var(--paper)}
[data-testid="stBottom"]>div{background:var(--paper)}

/* Slim title bar */
.rbo-bar{display:flex;align-items:center;gap:.65rem;background:var(--ink);color:#fff;padding:.65rem .9rem}
.rbo-bar img{width:34px;height:34px;border-radius:50%;display:block}
.rbo-bar b{font:600 1rem/1.1 var(--serif);display:block}
.rbo-bar span{font:400 .72rem/1.2 var(--sans);color:#cfcac6}

/* Chat area with the cinema and Christmas backdrop */
[data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stChatMessage"]){
  border:0 !important;border-radius:0;padding:.4rem .8rem .6rem;
  background:#14090e url("data:image/svg+xml;base64,__BG__") center/cover no-repeat}

/* Messages as round-avatar bubbles; user on the right */
[data-testid="stChatMessage"]{background:transparent !important;border:0;padding:.3rem 0;
  gap:.55rem;align-items:flex-end}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){flex-direction:row-reverse}
[data-testid^="stChatMessageAvatar"]{width:34px;height:34px;min-width:34px;border-radius:50% !important;
  overflow:hidden;background:#fff}
[data-testid^="stChatMessageAvatar"] img{width:100%;height:100%;border-radius:50%;object-fit:cover}
[data-testid="stChatMessageContent"]{flex:0 1 auto;max-width:80%;background:var(--paper);color:var(--ink);
  border-radius:14px 14px 14px 4px;padding:.6rem .8rem;box-shadow:0 1px 3px rgba(0,0,0,.35)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]{
  background:var(--red);color:#fff;border-radius:14px 14px 4px 14px}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) *{color:#fff}
[data-testid="stChatMessageContent"] p,[data-testid="stChatMessageContent"] li{
  font:400 .9rem/1.5 var(--sans);margin:0 0 .35rem}
[data-testid="stChatMessageContent"] ul{margin:.2rem 0 0;padding-left:1.1rem}
[data-testid="stChatMessageContent"] a{color:var(--red);text-decoration:underline}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) a{color:#fff}

/* Input */
[data-testid="stChatInput"]{border:1px solid #1a1a1a;border-radius:10px;background:var(--paper);box-shadow:none}
[data-testid="stChatInput"] textarea{font:400 .9rem/1.4 var(--sans);color:var(--ink)}
[data-testid="stChatInput"]:focus-within{border-color:var(--red);box-shadow:none}
[data-testid="stChatInput"] button{background:var(--red);color:#fff;border-radius:50%}
[data-testid="stChatInput"] button:hover{background:var(--ink)}
</style>
""".replace("__BG__", BG)
st.markdown(CSS, unsafe_allow_html=True)

st.markdown(f"""<div class="rbo-bar"><img src="data:image/png;base64,{BOT_B64}" alt="">
<div><b>RBO Cinema Guide</b><span>AI assistant · <a href="index.html" target="_blank" style="color:#c8102e;text-decoration:none">Open cinema page</a></span></div></div>""", unsafe_allow_html=True)

# ---- Messages scroll inside a fixed-height box so the panel stays small
box = st.container(height=440, border=False)
with box:
    with st.chat_message("assistant", avatar=BOT_AVATAR):
        st.markdown(WELCOME)
    for message in st.session_state.history:
        avatar = USER_AVATAR if message["role"] == "user" else BOT_AVATAR
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

prompt = st.chat_input("Ask about a production or screening" if api_key else "Chat is unavailable (no API key set)",
                       disabled=not api_key)
if prompt:
    st.session_state.history.append({"role": "user", "content": prompt})
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    with box:
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar=BOT_AVATAR):
            with st.spinner("Checking the guide…"):
                reply, trace = service.run_chat(st.session_state.history, api_key)
    st.session_state.history.append({"role": "assistant", "content": reply})
    st.session_state.trace = trace
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    st.rerun()
