"""Streamlit app: RBO Cinema page with integrated AI chat assistant.

Architecture (ref Final3):
- Main area: cinema page via components.html (srcdoc)
- Sidebar: AI chat assistant using native Streamlit chat components
- aiFab button: opens Streamlit sidebar (local chat, not external iframe)
- Nav links: target=_parent for page links, scrollIntoView for anchors
"""
import os
import re
import sys
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import html

sys.path.insert(0, str(Path(__file__).parent))
import service

BASE = Path(__file__).parent

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
                   initial_sidebar_state="collapsed")

view = st.query_params.get("view", "cinema")
device = st.query_params.get("device", "desktop")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@500;600&display=swap');
#MainMenu,footer,[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"]{display:none !important}
.stApp{background:#fff}
[data-testid="stMainBlockContainer"],.block-container{
  max-width:100% !important;padding:0 !important;gap:0 !important;
}
[data-testid="stSidebar"]{background:#000}
[data-testid="stSidebar"] *{color:#fff}
[data-testid="stSidebar"] .stMarkdown h3{
  font-family:'Lora',Georgia,serif;color:#fff;
  border-bottom:2px solid #c8102e;padding-bottom:8px;
}
[data-testid="stChatMessage"]{
  background:transparent !important;border:0;padding:.3rem 0;gap:.55rem;
}
[data-testid="stChatMessageAvatar"]{
  width:30px;height:30px;min-width:30px;
  border-radius:50% !important;overflow:hidden;margin-left:24px !important;
}
[data-testid="stChatMessageContent"]{
  flex:0 1 auto;max-width:85%;
  background:#1a1a1a;color:#fff;
  border-radius:14px 14px 14px 4px;padding:.5rem .75rem;
  font:400 .82rem/1.5 'Inter',sans-serif;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"]{
  background:#c8102e;color:#fff;border-radius:14px 14px 4px 14px;
}
[data-testid="stChatMessageContent"] a{color:#ff6b7d}
[data-testid="stChatInput"]{
  border:1px solid #333;border-radius:10px;background:#1a1a1a;
}
[data-testid="stChatInput"] textarea{color:#fff;font:400 .82rem/1.4 'Inter',sans-serif}
[data-testid="stChatInput"] button{background:#c8102e;color:#fff;border-radius:50%}
</style>
""", unsafe_allow_html=True)

if view == "storybook":
    html_file = BASE / "nutcracker-storybook.html"
elif view == "cinema" and device == "mobile":
    html_file = BASE / "nutcracker-cinema-mobile.html"
else:
    html_file = BASE / "nutcracker-cinema-desktop.html"

html_content = html_file.read_text(encoding="utf-8")

html_content = html_content.replace('href="nutcracker-storybook.html"', 'href="/?view=storybook" target="_parent"')
html_content = html_content.replace('href="nutcracker-storybook.html#m"', 'href="/?view=storybook" target="_parent"')
html_content = html_content.replace('href="index.html#m"', 'href="/?view=cinema&amp;device=mobile" target="_parent"')
html_content = html_content.replace('href="index.html#d"', 'href="/?view=cinema&amp;device=desktop" target="_parent"')
html_content = html_content.replace('href="index.html#find"', 'href="/?view=cinema" target="_parent"')

html_content = re.sub(r'<aside id="aiPanel"[\s\S]*?</aside>', '', html_content)
html_content = re.sub(r'#aiPanel\{[^}]*\}', '', html_content)
html_content = re.sub(r'#aiPanel\.open\{[^}]*\}', '', html_content)
html_content = re.sub(r'#aiPanel header\{[^}]*\}', '', html_content)
html_content = re.sub(r'#aiPanel header button\{[^}]*\}', '', html_content)
html_content = re.sub(r'#aiPanel iframe\{[^}]*\}', '', html_content)
html_content = re.sub(r'@media \(prefers-reduced-motion:reduce\)\{#aiPanel\{[^}]*\}\}', '', html_content)
html_content = re.sub(r"<script>\(function\(\)\{var f=document\.getElementById\('aiFab'[\s\S]*?</script>", '', html_content)

inject_js = """
<script>
(function(){
  try{
    var iframes=parent.document.querySelectorAll('iframe');
    for(var i=0;i<iframes.length;i++){
      try{if(iframes[i].contentWindow===window){
        var f=iframes[i];
        function setH(){f.style.height=parent.window.innerHeight+'px';f.setAttribute('height',parent.window.innerHeight);}
        setH();
        parent.window.addEventListener('resize',setH);
        setInterval(setH,300);
        break;
      }}catch(e2){}
    }
  }catch(e){}

  document.querySelectorAll('a[href^="#"]').forEach(function(a){
    a.addEventListener('click',function(e){
      var id=a.getAttribute('href').slice(1);
      var el=document.getElementById(id);
      if(el){e.preventDefault();el.scrollIntoView({behavior:'smooth',block:'start'});}
    });
  });

  var aiFab=document.getElementById('aiFab');
  if(aiFab){
    aiFab.onclick=function(e){
      e.preventDefault();
      try{
        var s=window.parent.document.querySelector('[data-testid="stSidebar"]');
        if(s){s.style.transform='none';s.style.transition='transform 0.3s ease';}
      }catch(err){}
    };
  }

  var ctrl=document.querySelector('.ctrl');
  if(ctrl&&aiFab){
    ctrl.appendChild(aiFab);
    aiFab.style.position='static';
    aiFab.style.right='auto';
    aiFab.style.bottom='auto';
  }
  if(ctrl){ctrl.style.bottom='70px';}
})();
</script>
"""

html_content = html_content.replace("</body>", inject_js + "\n</body>", 1)

html(html_content, height=1400, scrolling=True)

with st.sidebar:
    st.markdown("### 🎭 RBO Cinema Guide")
    st.caption("AI assistant for cinema screenings")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    bot_avatar = str(BASE / "assets" / "bot.png")
    user_avatar = str(BASE / "assets" / "user.png")

    chat_box = st.container(height=420, border=False)
    with chat_box:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"],
                                  avatar=bot_avatar if msg["role"] == "assistant" else user_avatar):
                st.write(msg["content"])

    prompt = st.chat_input("Ask about a production or screening")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        api_key = st.secrets.get("ZHIPU_API_KEY") or os.environ.get("ZHIPU_API_KEY")
        with st.spinner("Checking the guide..."):
            reply, trace = service.run_chat(st.session_state.messages, api_key)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()
