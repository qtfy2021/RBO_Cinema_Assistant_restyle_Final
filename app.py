"""Streamlit app: RBO Cinema page with integrated AI chat assistant.

Architecture (ref Final2 + Final3):
- Main area: cinema page via components.html (srcdoc)
- Storybook: separate view via data-nav navigation (no embedding, keeps srcdoc small)
- Sidebar: AI chat assistant using native Streamlit chat components (ref Final3)
- aiFab button: opens Streamlit sidebar (local chat, not external iframe)
- Nav links: JS navigation for page links, scrollIntoView for anchors
- To Top button: between motion and aiFab, styled like .ctrl buttons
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

try:
    ua = st.context.headers.get("User-Agent", "")
    if "Mobile" in ua or "Android" in ua or "iPhone" in ua:
        if device == "desktop":
            device = "mobile"
except:
    pass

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
[data-testid="stSidebar"] [data-testid="stChatInput"],
[data-testid="stSidebar"] [data-testid="stChatInput"] > div,
[data-testid="stSidebar"] [data-testid="stChatInput"] > div > div{
  background-color:#1a1a1a !important;
  border:1px solid #333 !important;
  border-radius:10px !important;
  padding:0 !important;
  margin:0 !important;
}
[data-testid="stSidebar"] [data-testid="stChatInput"] textarea{
  color:#fff !important;
  caret-color:#fff !important;
  background-color:#1a1a1a !important;
  font:400 .82rem/1.4 'Inter',sans-serif !important;
  min-height:32px !important;
  max-height:60px !important;
  padding:6px 10px !important;
  border:0 !important;
  outline:none !important;
  resize:none !important;
  -webkit-text-fill-color:#fff !important;
}
[data-testid="stSidebar"] [data-testid="stChatInput"] textarea::placeholder{
  color:#888 !important;
  -webkit-text-fill-color:#888 !important;
}
[data-testid="stSidebar"] [data-testid="stChatInput"] button{
  background:#c8102e !important;color:#fff !important;border-radius:50% !important;
}
</style>
""", unsafe_allow_html=True)

if view == "storybook":
    html_file = BASE / "nutcracker-storybook.html"
elif view == "cinema" and device == "mobile":
    html_file = BASE / "nutcracker-cinema-mobile.html"
else:
    html_file = BASE / "nutcracker-cinema-desktop.html"

html_content = html_file.read_text(encoding="utf-8")

html_content = html_content.replace('href="nutcracker-storybook.html"', 'href="#" data-storybook="1"')
html_content = html_content.replace('href="nutcracker-storybook.html#m"', 'href="#" data-storybook="1"')
html_content = html_content.replace('href="index.html#m"', 'href="#" data-nav="mobile"')
html_content = html_content.replace('href="index.html#d"', 'href="#" data-nav="desktop"')
html_content = html_content.replace('href="index.html#find"', 'href="#" data-nav="cinema"')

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
    if(a.hasAttribute('data-nav'))return;
    a.addEventListener('click',function(e){
      var id=a.getAttribute('href').slice(1);
      var el=document.getElementById(id);
      if(el){e.preventDefault();el.scrollIntoView({behavior:'smooth',block:'start'});}
    });
  });

  document.querySelectorAll('a[data-nav]').forEach(function(a){
    a.addEventListener('click',function(e){
      e.preventDefault();
      var nav=a.getAttribute('data-nav');
      try{
        var pu=window.parent.location.href.split('?')[0];
        if(nav==='mobile')window.parent.location.href=pu+'?view=cinema&device=mobile';
        else if(nav==='desktop')window.parent.location.href=pu+'?view=cinema&device=desktop';
        else if(nav==='cinema')window.parent.location.href=pu+'?view=cinema';
      }catch(err){}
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

  var aiFab=document.getElementById('aiFab');
  if(aiFab){
    aiFab.onclick=function(e){
      e.preventDefault();
      try{
        var pdoc=window.parent.document;
        var btn=pdoc.querySelector('[data-testid="collapsedControl"]');
        if(btn){btn.click();return;}
        var btns=pdoc.querySelectorAll('button');
        for(var i=0;i<btns.length;i++){
          var label=btns[i].getAttribute('aria-label')||'';
          if(label.indexOf('sidebar')>=0||label.indexOf('Open')>=0){
            btns[i].click();return;
          }
        }
        var s=pdoc.querySelector('[data-testid="stSidebar"]');
        if(s){s.style.cssText='transform:none !important;visibility:visible !important;transition:transform 0.3s ease !important;';}
      }catch(err){}
    };
  }

  var ctrl=document.querySelector('.ctrl');
  if(ctrl){
    var isMobile=window.innerWidth<700||document.body.clientWidth<700;
    if(isMobile){
      ctrl.style.cssText='position:fixed;right:8px;bottom:40px;z-index:50;display:flex;gap:4px;align-items:center;flex-wrap:wrap;justify-content:flex-end';
    }else{
      ctrl.style.cssText='position:fixed;right:18px;bottom:70px;z-index:50;display:flex;gap:8px;align-items:center;flex-wrap:nowrap';
    }
    var toTopBtn=document.createElement('button');
    toTopBtn.textContent=isMobile?'Top':'To Top';
    toTopBtn.onclick=function(){
      document.body.scrollIntoView({behavior:'smooth',block:'start'});
    };
    ctrl.appendChild(toTopBtn);
    if(aiFab){
      ctrl.appendChild(aiFab);
      aiFab.style.position='static';
      aiFab.style.right='auto';
      aiFab.style.bottom='auto';
      aiFab.style.margin='0';
      aiFab.style.boxShadow='none';
      if(isMobile){
        var aiFabI=aiFab.querySelector('i');
        if(aiFabI){aiFabI.style.display='none';}
        var aiFabNodes=aiFab.childNodes;
        for(var k=0;k<aiFabNodes.length;k++){
          if(aiFabNodes[k].nodeType===3){aiFabNodes[k].nodeValue='Guide';}
        }
        var musicBtn=ctrl.querySelector('#music');
        if(musicBtn){musicBtn.textContent='Music';}
        var motionBtn=ctrl.querySelector('#motion');
        if(motionBtn){motionBtn.textContent='FX';}
        toTopBtn.textContent='Top';
        var allBtns=ctrl.querySelectorAll('button');
        for(var b=0;b<allBtns.length;b++){
          allBtns[b].style.cssText='padding:7px 10px;font-size:11px;border-radius:4px;background:rgba(0,0,0,.7);border:1px solid rgba(255,255,255,.5);color:#fff;font-family:Arial,sans-serif;line-height:1.3;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center';
        }
      }else{
        aiFab.style.borderRadius='0';
        aiFab.style.padding='11px 18px';
        aiFab.style.font='400 14px/1 Arial';
      }
    }
    if(isMobile){
      setTimeout(function(){
        var btns=ctrl.querySelectorAll('button');
        if(btns.length>=2){
          var hasWrap=false;
          for(var i=1;i<btns.length;i++){
            if(btns[i].offsetTop>btns[0].offsetTop+2){hasWrap=true;break;}
          }
          if(hasWrap){
            ctrl.style.bottom='160px';
          }
        }
      },300);
    }
  }
})();
</script>
"""

html_content = html_content.replace("</body>", inject_js + "\n</body>", 1)

if view != "storybook":
    storybook_raw = (BASE / "nutcracker-storybook.html").read_text(encoding="utf-8")
    storybook_escaped = storybook_raw.replace("</textarea>", "&lt;/textarea&gt;")
    storybook_tag = f'<textarea id="storybook-content" style="display:none">{storybook_escaped}</textarea>'
    html_content = html_content.replace("</body>", storybook_tag + "\n</body>", 1)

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
