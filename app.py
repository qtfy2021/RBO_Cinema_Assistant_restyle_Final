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

page = st.query_params.get("page", "desktop")

page_files = {
    "desktop": "nutcracker-cinema-desktop.html",
    "mobile": "nutcracker-cinema-mobile.html",
    "storybook": "nutcracker-storybook.html",
}

html_file = BASE / page_files.get(page, page_files["desktop"])
html_content = html_file.read_text(encoding="utf-8")

link_fix_js = """<script>document.addEventListener('DOMContentLoaded',function(){
var links=document.getElementsByTagName('a');
for(var i=0;i<links.length;i++){
  (function(a){
    var h=a.getAttribute('href')||'';
    if(h.indexOf('nutcracker-storybook.html')===0){
      a.addEventListener('click',function(e){e.preventDefault();try{window.top.location.href='?page=storybook';}catch(e1){try{window.parent.location.search='?page=storybook';}catch(e2){}}});
    }else if(h.indexOf('index.html#m')===0){
      a.addEventListener('click',function(e){e.preventDefault();try{window.top.location.href='?page=mobile';}catch(e1){try{window.parent.location.search='?page=mobile';}catch(e2){}}});
    }else if(h.indexOf('index.html#d')===0||h.indexOf('index.html#find')===0){
      a.addEventListener('click',function(e){e.preventDefault();try{window.top.location.href='?page=desktop';}catch(e1){try{window.parent.location.search='?page=desktop';}catch(e2){}}});
    }else if(h.charAt(0)==='#'&&h.length>1){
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
  var ctrl=document.querySelector('.ctrl');
  var aiFab=document.getElementById('aiFab');
  var aiPanel=document.getElementById('aiPanel');

  if(ctrl&&aiFab){
    ctrl.appendChild(aiFab);
    aiFab.style.position='static';
    aiFab.style.right='auto';
    aiFab.style.bottom='auto';
  }

  var target=ctrl||aiFab;
  if(!target)return;

  target.style.position='absolute';
  target.style.right='18px';
  target.style.bottom='auto';
  target.style.zIndex='50';

  function update(){
    var bh=target.offsetHeight;
    try{
      var ph=parent.window.innerHeight;
      var ir=window.frameElement.getBoundingClientRect();
      target.style.top=Math.max(18,ph-ir.top-bh-18)+'px';
    }catch(e){
      target.style.top=(window.innerHeight-bh-18+window.scrollY)+'px';
    }
  }

  update();
  window.addEventListener('scroll',update);
  parent.window.addEventListener('scroll',update);
  window.addEventListener('resize',update);
  parent.window.addEventListener('resize',update);
  setInterval(update,200);

  if(aiPanel){
    aiPanel.style.position='absolute';
    function updatePanel(){
      try{
        var ir=window.frameElement.getBoundingClientRect();
        var ph=parent.window.innerHeight;
        aiPanel.style.top=Math.max(0,-ir.top)+'px';
        aiPanel.style.height=ph+'px';
      }catch(e){
        aiPanel.style.top='0';
        aiPanel.style.height=window.innerHeight+'px';
      }
    }
    updatePanel();
    parent.window.addEventListener('scroll',updatePanel);
    parent.window.addEventListener('resize',updatePanel);
    setInterval(updatePanel,200);
  }
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);
else init();
})();</script>"""

html_content = html_content.replace("</body>", link_fix_js + float_fix_js + "</body>")

components.html(html_content, width="100%", height=1080, scrolling=True)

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
