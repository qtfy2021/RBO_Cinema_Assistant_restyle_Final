"""Background HTTP server: serves static cinema files, injects chat assistant UI into existing aiPanel, and provides /api/chat endpoint."""
import json
import os
import subprocess
import sys
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

BASE_DIR = Path(__file__).parent
PORT = 8765

CHAT_INJECT_CSS = """
<style id="rbo-chat-css">
#aiPanel header{display:flex;justify-content:space-between;align-items:center;background:#000;color:#fff;padding:0 14px 0 18px}
#aiPanel header .rbo-head-title{font-family:Lora,Georgia,serif;font-size:1.05rem;font-weight:500}
#aiPanel header .rbo-head-sub{font-size:.72rem;color:#cfcac6}
#aiPanel header button{background:none;border:0;color:#fff;font:400 26px/1 Arial;padding:6px 14px;cursor:pointer}
#rbo-chat-body{flex:1;overflow-y:auto;padding:14px 16px;background:#f5f4f2}
.rbo-msg-row{display:flex;align-items:flex-start;gap:12px;margin:10px 4px 10px 22px}
.rbo-msg-row.user{flex-direction:row-reverse;margin:10px 22px 10px 4px}
.rbo-avatar{width:38px;height:38px;border-radius:50%;flex-shrink:0;overflow:hidden;
  display:flex;align-items:center;justify-content:center}
.rbo-avatar img{width:100%;height:100%;object-fit:cover;border-radius:50%}
.rbo-avatar.bot{background:#000}
.rbo-avatar.user{background:#c8102e}
.rbo-msg{padding:10px 16px;border-radius:12px;max-width:78%;font-size:.9rem;line-height:1.5}
.rbo-msg.bot{background:#fff;border-left:3px solid #c8102e;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.rbo-msg.user{background:#c8102e;color:#fff;border-radius:12px 12px 4px 12px}
#rbo-chat-input{padding:10px 14px;background:#fff;border-top:1px solid #d6d3d0;display:flex;gap:8px}
#rbo-chat-input textarea{flex:1;border:1px solid #000;border-radius:8px;padding:8px 10px;font-size:.9rem;
  resize:none;height:44px;max-height:80px;font-family:inherit}
#rbo-chat-input button{background:#000;color:#fff;border:none;border-radius:8px;width:44px;height:44px;
  cursor:pointer;font-size:18px;display:flex;align-items:center;justify-content:center}
#rbo-chat-input button:hover{background:#c8102e}
.rbo-chat-loading{display:flex;align-items:center;justify-content:center;padding:20px;color:#666;font-size:.85rem}
</style>
"""

CHAT_INJECT_JS = """
<script id="rbo-chat-js">
(function(){
  var panel=document.getElementById('aiPanel');
  if(!panel)return;
  var iframe=panel.querySelector('iframe');
  if(iframe){iframe.remove()}
  var header=panel.querySelector('header');
  if(header){
    header.innerHTML='<div><div class="rbo-head-title">RBO Cinema Guide</div><div class="rbo-head-sub">AI assistant</div></div><button type="button" id="aiClose" aria-label="Close">&times;</button>';
  }
  var body=document.createElement('div');
  body.id='rbo-chat-body';
  var inputWrap=document.createElement('div');
  inputWrap.id='rbo-chat-input';
  inputWrap.innerHTML='<textarea id="rbo-chat-text" placeholder="Ask about a production or screening..." rows="1"></textarea><button id="rbo-chat-send">&#10148;</button>';
  panel.appendChild(body);
  panel.appendChild(inputWrap);

  var text=document.getElementById('rbo-chat-text');
  var sendBtn=document.getElementById('rbo-chat-send');
  var closeBtn=document.getElementById('aiClose');
  var history=[{role:'assistant',content:"Hi, I'm the RBO Cinema Guide. Ask me about productions, screenings, or what might suit you!"}];
  var loading=false;

  function addMsg(role,content){
    var row=document.createElement('div');
    row.className='rbo-msg-row '+(role==='user'?'user':'bot');
    var avatar=document.createElement('div');
    avatar.className='rbo-avatar '+(role==='user'?'user':'bot');
    var img=document.createElement('img');
    img.src=role==='user'?'/assets/user.png':'/assets/bot.png';
    img.alt=role==='user'?'user':'bot';
    avatar.appendChild(img);
    var msg=document.createElement('div');
    msg.className='rbo-msg '+(role==='user'?'user':'bot');
    msg.textContent=content;
    row.appendChild(avatar);
    row.appendChild(msg);
    body.appendChild(row);
    body.scrollTop=body.scrollHeight;
  }

  addMsg('assistant',"Hi, I'm the RBO Cinema Guide. Ask me about productions, screenings, or what might suit you!");

  if(closeBtn){closeBtn.onclick=function(){
    panel.classList.remove('open');
    var fab=document.getElementById('aiFab');
    if(fab)fab.setAttribute('aria-expanded','false');
    panel.setAttribute('aria-hidden','true');
  }}

  function send(){
    if(loading)return;
    var msg=text.value.trim();
    if(!msg)return;
    text.value='';
    history.push({role:'user',content:msg});
    addMsg('user',msg);
    loading=true;
    var ld=document.createElement('div');
    ld.className='rbo-chat-loading';ld.id='rbo-loading';
    ld.textContent='Checking the guide...';
    body.appendChild(ld);
    body.scrollTop=body.scrollHeight;

    fetch('/api/chat',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({messages:history})
    }).then(function(r){return r.json()}).then(function(data){
      var el=document.getElementById('rbo-loading');
      if(el)el.remove();
      loading=false;
      if(data.reply){
        history.push({role:'assistant',content:data.reply});
        addMsg('assistant',data.reply);
      }else if(data.error){
        addMsg('assistant','Sorry, I had a problem: '+data.error);
      }
    }).catch(function(e){
      var el=document.getElementById('rbo-loading');
      if(el)el.remove();
      loading=false;
      addMsg('assistant','Sorry, I could not connect. Please try again.');
    });
  }

  sendBtn.onclick=send;
  text.onkeydown=function(e){
    if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send()}
  };
})();
</script>
"""


def injectChat(html: str) -> str:
    if "</body>" not in html:
        return html
    injection = CHAT_INJECT_CSS + CHAT_INJECT_JS
    return html.replace("</body>", injection + "</body>")


class CinemaHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._serveInjected("index.html")
        elif self.path.endswith(".html"):
            self._serveInjected(self.path.lstrip("/"))
        else:
            super().do_GET()

    def _serveInjected(self, filename: str):
        filepath = BASE_DIR / filename
        if not filepath.exists():
            self.send_error(404)
            return
        content = filepath.read_text(encoding="utf-8")
        content = injectChat(content)
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(encoded)

    def do_POST(self):
        if self.path == "/api/chat":
            self._handleChat()
        else:
            self.send_error(404)

    def _handleChat(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            body = json.loads(raw)
            messages = body.get("messages", [])
            apiKey = os.environ.get("ZHIPU_API_KEY")
            if not apiKey:
                secretsPath = BASE_DIR / ".streamlit" / "secrets.toml"
                if secretsPath.exists():
                    try:
                        import tomllib
                        with open(secretsPath, "rb") as f:
                            secrets = tomllib.load(f)
                        apiKey = secrets.get("ZHIPU_API_KEY")
                    except Exception:
                        pass
            sys.path.insert(0, str(BASE_DIR))
            import service
            reply, trace = service.run_chat(messages, apiKey)
            response = json.dumps({"reply": reply, "trace": trace})
        except Exception as e:
            response = json.dumps({"error": str(e)})

        encoded = response.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(encoded)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, *args):
        pass


def isRunning() -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def startServer():
    """Start the HTTP server in a subprocess so it survives Streamlit script reruns."""
    if isRunning():
        return
    launcher = (
        f"import sys; sys.path.insert(0, {str(BASE_DIR)!r}); "
        f"from cinema_server import CinemaHandler, PORT, BASE_DIR; "
        f"from http.server import HTTPServer; "
        f"HTTPServer(('127.0.0.1', PORT), CinemaHandler).serve_forever()"
    )
    subprocess.Popen(
        [sys.executable, "-c", launcher],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(BASE_DIR),
    )