"""Streamlit app: RBO Cinema page with integrated AI chat assistant.

Architecture (ref Final2):
- Modified HTML written to temp file, rendered via st.iframe (src, not srcdoc)
- Anchor links: scrollIntoView inside iframe
- Storybook links: JS overlay (no Streamlit rerun)
- Page links (mobile/desktop): target=_parent navigation
- Chat assistant: Streamlit sidebar + aiFab/aiPanel in HTML
"""
import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import service

BASE = Path(__file__).parent
APP_PAGE = BASE / "_app_page.html"

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
                   initial_sidebar_state="collapsed")

view = st.query_params.get("view", "cinema")
device = st.query_params.get("device", "desktop")

if view == "storybook":
    html_file = BASE / "nutcracker-storybook.html"
elif view == "cinema" and device == "mobile":
    html_file = BASE / "nutcracker-cinema-mobile.html"
else:
    html_file = BASE / "nutcracker-cinema-desktop.html"

html_content = html_file.read_text(encoding="utf-8")

html_content = html_content.replace('href="nutcracker-storybook.html"', 'href="#" data-storybook="1"')
html_content = html_content.replace('href="nutcracker-storybook.html#m"', 'href="#" data-storybook="1"')
html_content = html_content.replace('href="index.html#m"', 'href="/?view=cinema&amp;device=mobile" target="_parent"')
html_content = html_content.replace('href="index.html#d"', 'href="/?view=cinema&amp;device=desktop" target="_parent"')
html_content = html_content.replace('href="index.html#find"', 'href="#" data-back="1"')

storybook_raw = (BASE / "nutcracker-storybook.html").read_text(encoding="utf-8")
storybook_escaped = storybook_raw.replace("</textarea>", "&lt;/textarea&gt;")

nav_fix_js = """
<script>
(function(){
  document.querySelectorAll('a[href^="#"]').forEach(function(a){
    a.addEventListener('click',function(e){
      var id=a.getAttribute('href').slice(1);
      var el=document.getElementById(id);
      if(el){e.preventDefault();el.scrollIntoView({behavior:'smooth',block:'start'});}
    });
  });
  document.querySelectorAll('a[data-storybook]').forEach(function(a){
    a.addEventListener('click',function(e){
      e.preventDefault();
      var ta=document.getElementById('storybook-content');
      if(!ta)return;
      var content=ta.value;
      var overlay=document.createElement('div');
      overlay.id='storybook-overlay';
      overlay.style.cssText='position:fixed;top:0;left:0;width:100%;height:100%;z-index:99999;background:#000;';
      var frame=document.createElement('iframe');
      frame.style.cssText='width:100%;height:100%;border:none;';
      frame.srcdoc=content;
      overlay.appendChild(frame);
      var backBtn=document.createElement('button');
      backBtn.innerHTML='&larr; Back to Guide';
      backBtn.style.cssText='position:fixed;top:12px;left:12px;z-index:100000;background:#c8102e;color:#fff;border:none;padding:8px 16px;font-size:14px;font-weight:600;cursor:pointer;border-radius:6px;font-family:Inter,Arial,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.3);';
      backBtn.onclick=function(){overlay.remove();};
      overlay.appendChild(backBtn);
      document.body.appendChild(overlay);
    });
  });
  document.querySelectorAll('a[data-back]').forEach(function(a){
    a.addEventListener('click',function(e){
      e.preventDefault();
      var ov=document.getElementById('storybook-overlay');
      if(ov)ov.remove();
    });
  });
  var ctrl=document.querySelector('.ctrl');
  var aiFab=document.getElementById('aiFab');
  if(ctrl&&aiFab){
    ctrl.appendChild(aiFab);
    aiFab.style.position='static';
    aiFab.style.right='auto';
    aiFab.style.bottom='auto';
  }
  if(ctrl){
    ctrl.style.bottom='70px';
  }
})();
</script>
"""

storybook_template = f'<textarea id="storybook-content" style="display:none">{storybook_escaped}</textarea>'

html_content = html_content.replace("</body>", nav_fix_js + storybook_template + "\n</body>", 1)

APP_PAGE.write_text(html_content, encoding="utf-8")

st.markdown("""
<style>
.stApp{padding-top:0 !important;background:#000 !important}
.stApp > header,.stApp > footer,#MainMenu,
[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"]{display:none !important}
.stApp iframe{
  position:fixed !important;
  top:0 !important;left:0 !important;
  width:100% !important;height:100vh !important;
  border:none !important;z-index:1 !important;
}
[data-testid="stSkeleton"]{display:none !important}
.stSpinner{display:none !important}
</style>
""", unsafe_allow_html=True)

st.iframe(APP_PAGE, height="stretch")

with st.sidebar:
    st.title("RBO Cinema Guide")
    st.caption("AI assistant")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    bot_avatar = str(BASE / "assets" / "bot.png")
    user_avatar = str(BASE / "assets" / "user.png")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"],
                              avatar=bot_avatar if msg["role"] == "assistant" else user_avatar):
            st.write(msg["content"])

    if prompt := st.chat_input("Ask about a production or screening"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=user_avatar):
            st.write(prompt)

        api_key = st.secrets.get("ZHIPU_API_KEY") or os.environ.get("ZHIPU_API_KEY")

        with st.chat_message("assistant", avatar=bot_avatar):
            with st.spinner("Checking the guide..."):
                reply, trace = service.run_chat(st.session_state.messages, api_key)
            st.write(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})
