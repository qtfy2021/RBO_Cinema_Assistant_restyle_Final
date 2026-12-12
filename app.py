"""Streamlit entry point: embeds cinema page directly, chat assistant in sidebar."""
import os
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).parent))
import service

BASE = Path(__file__).parent

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"]{display:none !important}
.stApp{padding:0 !important;margin:0 !important;background:#fff !important}
.main,.block-container,[data-testid="stMain"],[data-testid="stMainBlockContainer"]{
  padding:0 !important;margin:0 !important;max-width:none !important}
section[data-testid="stMain"]{padding:0 !important}
section[data-testid="stMain"] iframe{width:100% !important;height:100vh !important;border:0 !important}
</style>
""", unsafe_allow_html=True)

view = st.query_params.get("view", "cinema")
device = st.query_params.get("device", "desktop")

if view == "storybook":
    html_file = BASE / "nutcracker-storybook.html"
elif view == "cinema" and device == "mobile":
    html_file = BASE / "nutcracker-cinema-mobile.html"
else:
    html_file = BASE / "nutcracker-cinema-desktop.html"

html_content = html_file.read_text(encoding="utf-8")

html_content = html_content.replace('href="nutcracker-storybook.html"', 'href="/?view=storybook" target="_parent"')
html_content = html_content.replace('href="nutcracker-storybook.html#m"', 'href="/?view=storybook" target="_parent"')
html_content = html_content.replace('href="index.html#m"', 'href="/?view=cinema&device=mobile" target="_parent"')
html_content = html_content.replace('href="index.html#d"', 'href="/?view=cinema&device=desktop" target="_parent"')
html_content = html_content.replace('href="index.html#find"', 'href="/?view=cinema" target="_parent"')

anchor_fix_js = """<script>document.addEventListener('DOMContentLoaded',function(){
var links=document.getElementsByTagName('a');
for(var i=0;i<links.length;i++){
  (function(a){
    var h=a.getAttribute('href')||'';
    if(h.charAt(0)==='#'&&h.length>1){
      a.addEventListener('click',function(e){
        e.preventDefault();
        var el=document.getElementById(h.substring(1));
        if(!el)return;
        try{
          var ir=window.frameElement.getBoundingClientRect();
          var er=el.getBoundingClientRect();
          window.top.scrollTo({top:window.top.scrollY+ir.top+er.top-10,behavior:'smooth'});
        }catch(e3){
          el.scrollIntoView({behavior:'smooth'});
        }
      });
    }
  })(links[i]);
}
});</script>"""

float_fix_js = """<script>(function(){
function init(){
  try{
    var iframes=parent.document.querySelectorAll('iframe');
    var f=null;
    for(var i=0;i<iframes.length;i++){
      try{if(iframes[i].contentWindow===window){f=iframes[i];break;}}catch(e2){}
    }
    if(!f)f=window.frameElement;
    if(f){
      function setH(){
        var ph=parent.window.innerHeight;
        f.style.height=ph+'px';
        f.setAttribute('height',ph);
      }
      setH();
      parent.window.addEventListener('resize',setH);
      setInterval(setH,300);
    }
  }catch(e){}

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
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);
else init();
})();</script>"""

html_content = html_content.replace("</body>", anchor_fix_js + float_fix_js + "</body>")

components.html(html_content, width="100%", height=1400, scrolling=True)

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
