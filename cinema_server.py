"""Background HTTP server: serves static cinema files, injects chat assistant UI, and provides /api/chat endpoint."""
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
#rbo-chat-btn{position:fixed;right:20px;bottom:20px;z-index:9998;width:56px;height:56px;border-radius:50%;
  background:#c8102e;color:#fff;border:none;cursor:pointer;font-size:22px;display:flex;align-items:center;
  justify-content:center;box-shadow:0 4px 16px rgba(0,0,0,.3);transition:transform .2s}
#rbo-chat-btn:hover{transform:scale(1.08)}
#rbo-chat-panel{position:fixed;top:0;right:-420px;width:400px;height:100vh;z-index:9999;
  background:#fff;box-shadow:-4px 0 24px rgba(0,0,0,.15);display:flex;flex-direction:column;
  transition:right .3s ease;font-family:Inter,Helvetica,Arial,sans-serif}
#rbo-chat-panel.open{right:0}
#rbo-chat-head{background:#000;color:#fff;padding:14px 18px;display:flex;align-items:center;
  justify-content:space-between;gap:10px}
#rbo-chat-head b{font-family:Lora,Georgia,serif;font-size:1.05rem;font-weight:500}
#rbo-chat-head span{font-size:.72rem;color:#cfcac6}
#rbo-chat-close{background:none;border:none;color:#fff;font-size:22px;cursor:pointer;line-height:1}
#rbo-chat-body{flex:1;overflow-y:auto;padding:12px 16px;background:#f5f4f2}
.rbo-msg-row{display:flex;align-items:flex-start;gap:10px;margin:8px 4px 8px 12px}
.rbo-msg-row.bot{flex-direction:row}
.rbo-msg-row.user{flex-direction:row-reverse}
.rbo-avatar{width:36px;height:36px;border-radius:50%;flex-shrink:0;overflow:hidden;
  display:flex;align-items:center;justify-content:center}
.rbo-avatar img{width:100%;height:100%;object-fit:cover;border-radius:50%}
.rbo-avatar.bot{background:#000}
.rbo-avatar.user{background:#c8102e}
.rbo-msg{padding:10px 18px;border-radius:12px;max-width:80%;font-size:.9rem;line-height:1.5}
.rbo-msg.bot{background:#fff;border-left:3px solid #c8102e;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.rbo-msg.user{background:#c8102e;color:#fff;border-radius:12px 12px 4px 12px}
#rbo-chat-input{padding:10px 14px;background:#fff;border-top:1px solid #d6d3d0;display:flex;gap:8px}
#rbo-chat-input textarea{flex:1;border:1px solid #000;border-radius:8px;padding:8px 10px;font-size:.9rem;
  resize:none;height:44px;max-height:80px;font-family:inherit}
#rbo-chat-input button{background:#000;color:#fff;border:none;border-radius:8px;width:44px;height:44px;
  cursor:pointer;font-size:18px;display:flex;align-items:center;justify-content:center}
#rbo-chat-input button:hover{background:#c8102e}
.rbo-chat-loading{display:flex;align-items:center;justify-content:center;padding:20px;color:#666;font-size:.85rem}
@media(max-width:520px){
  #rbo-chat-panel{width:100%;right:-100%}
  #rbo-chat-panel.open{right:0}
  #rbo-chat-btn{right:16px;bottom:16px;width:48px;height:48px;font-size:18px}
}
</style>
"""

CHAT_INJECT_HTML = """
<div id="rbo-chat-btn" title="Ask the Guide">&#128172;</div>
<div id="rbo-chat-panel">
  <div id="rbo-chat-head">
    <div><b>RBO Cinema Guide</b><br><span>AI assistant</span></div>
    <button id="rbo-chat-close">&times;</button>
  </div>
  <div id="rbo-chat-body">
    <div class="rbo-msg-row bot"><div class="rbo-avatar bot"><img src="/assets/bot.png" alt="bot"></div><div class="rbo-msg bot">Hi, I'm the RBO Cinema Guide. Ask me about productions, screenings, or what might suit you!</div></div>
  </div>
  <div id="rbo-chat-input">
    <textarea id="rbo-chat-text" placeholder="Ask about a production or screening..." rows="1"></textarea>
    <button id="rbo-chat-send">&#10148;</button>
  </div>
</div>
"""

CHAT_INJECT_JS = """
<script id="rbo-chat-js">
(function(){
  var btn=document.getElementById('rbo-chat-btn');
  var panel=document.getElementById('rbo-chat-panel');
  var closeBtn=document.getElementById('rbo-chat-close');
  var body=document.getElementById('rbo-chat-body');
  var text=document.getElementById('rbo-chat-text');
  var sendBtn=document.getElementById('rbo-chat-send');
  var history=[{role:'assistant',content:"Hi, I'm the RBO Cinema Guide. Ask me about productions, screenings, or what might suit you!"}];
  var loading=false;

  btn.onclick=function(){panel.classList.add('open')};
  closeBtn.onclick=function(){panel.classList.remove('open')};

  function addMsg(role,content){
    var row=document.createElement('div');
    row.className='rbo-msg-row '+(role==='user'?'user':'bot');
    var avatar=document.createElement('div');
    avatar.className='rbo-avatar '+(role==='user'?'user':'bot');
    avatar.innerHTML=role==='user'?'<img src="/assets/user.png" alt="user">':'<img src="/assets/bot.png" alt="bot">';
    var msg=document.createElement('div');
    msg.className='rbo-msg '+(role==='user'?'user':'bot');
    msg.textContent=content;
    row.appendChild(avatar);
    row.appendChild(msg);
    body.appendChild(row);
    body.scrollTop=body.scrollHeight;
  }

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
    injection = CHAT_INJECT_CSS + CHAT_INJECT_HTML + CHAT_INJECT_JS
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