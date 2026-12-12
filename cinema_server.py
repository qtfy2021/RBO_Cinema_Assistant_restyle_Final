"""Background HTTP server: serves static cinema files, injects local chat widget (rbo-chat-btn), and provides /api/chat endpoint. aiFab/aiPanel remain untouched (iframe to Streamlit Cloud)."""
import json
import os
import subprocess
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

BASE_DIR = Path(__file__).parent
PORT = 8765

CHAT_INJECT_CSS = """
<style id="rbo-chat-css">
.rbo-chat-toggle{position:fixed;right:18px;bottom:18px;z-index:40;display:flex;align-items:center;gap:8px;
  background:#000;color:#fff;border:1px solid #fff;border-radius:999px;padding:8px 16px 8px 8px;
  font:600 14px/1 var(--sans,Inter,Arial,sans-serif);cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.35)}
.rbo-chat-toggle:hover{background:#c8102e}
.rbo-chat-toggle i{width:30px;height:30px;border-radius:50%;background:#c8102e;display:grid;place-items:center;
  font:normal 700 12px/1 Arial}
.rbo-chat-toggle:hover i{background:#000}
.rbo-chat-panel{position:fixed;right:24px;bottom:90px;z-index:9998;width:380px;max-width:calc(100vw - 48px);
  height:520px;max-height:calc(100vh - 120px);background:#fff;border-radius:16px;
  box-shadow:0 8px 32px rgba(0,0,0,0.2);display:none;flex-direction:column;overflow:hidden;
  font-family:'Inter',Helvetica,Arial,sans-serif}
.rbo-chat-panel.open{display:flex}
.rbo-chat-header{display:flex;align-items:center;gap:10px;background:#000;color:#fff;padding:12px 16px;flex-shrink:0}
.rbo-chat-header img{width:34px;height:34px;border-radius:50%}
.rbo-chat-header b{font:600 1rem/1.1 'Lora',Georgia,serif}
.rbo-chat-header span{font:400 .72rem/1.2 'Inter',sans-serif;color:#cfcac6}
.rbo-chat-header .rbo-close-btn{margin-left:auto;background:none;border:none;color:#fff;font-size:20px;cursor:pointer;padding:4px 8px}
.rbo-chat-body{flex:1;overflow-y:auto;padding:12px 16px 12px 32px;background:#14090e}
.rbo-chat-msg{display:flex;gap:10px;margin-bottom:10px;align-items:flex-end}
.rbo-chat-msg.user{flex-direction:row-reverse}
.rbo-chat-msg .rbo-avatar{width:30px;height:30px;border-radius:50%;overflow:hidden;flex-shrink:0;background:#fff}
.rbo-chat-msg .rbo-avatar img{width:100%;height:100%;object-fit:cover}
.rbo-chat-msg .rbo-bubble{max-width:75%;padding:8px 12px;border-radius:14px 14px 14px 4px;
  font:400 .85rem/1.5 'Inter',sans-serif;background:#fff;color:#000;box-shadow:0 1px 3px rgba(0,0,0,0.3)}
.rbo-chat-msg.user .rbo-bubble{background:#c8102e;color:#fff;border-radius:14px 14px 4px 14px}
.rbo-chat-msg.user .rbo-bubble a{color:#fff}
.rbo-chat-msg .rbo-bubble a{color:#c8102e;text-decoration:underline}
.rbo-chat-input-area{flex-shrink:0;padding:10px 12px;background:#fff;border-top:1px solid #e0e0e0;display:flex;gap:8px}
.rbo-chat-input-area textarea{flex:1;border:1px solid #1a1a1a;border-radius:10px;padding:8px 12px;
  font:400 .85rem/1.4 'Inter',sans-serif;resize:none;height:40px;max-height:80px}
.rbo-chat-input-area button{background:#c8102e;color:#fff;border:none;border-radius:50%;width:36px;height:36px;
  cursor:pointer;font-size:16px;flex-shrink:0}
.rbo-chat-input-area button:hover{background:#000}
.rbo-chat-input-area button:disabled{opacity:0.4;cursor:not-allowed}
@media (max-width:700px){.rbo-chat-toggle{right:14px;bottom:14px;width:52px;height:52px;padding:0;justify-content:center;font-size:0;gap:0}
  .rbo-chat-toggle i{width:46px;height:46px;font-size:15px}
  .rbo-chat-panel{right:14px;bottom:72px;width:calc(100vw - 28px);max-width:none}}
</style>
"""

CHAT_INJECT_JS = """
<script id="rbo-chat-js">
(function(){
  var botAvatarUrl='/assets/bot.png';
  var userAvatarUrl='/assets/user.png';
  var chatOpen=false;
  var messages=[];
  var loading=false;
  var svgIcon='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/></svg>';
  var toggleOpenHtml='<i>'+svgIcon+'</i>\\u00D7';
  var toggleClosedHtml='<i>'+svgIcon+'</i>Ask the Guide';

  function createWidget(){
    var toggle=document.createElement('button');
    toggle.className='rbo-chat-toggle';
    toggle.id='rbo-chat-btn';
    toggle.title='Ask the Guide';
    toggle.innerHTML=toggleClosedHtml;
    toggle.onclick=toggleChat;

    var panel=document.createElement('div');
    panel.className='rbo-chat-panel';
    panel.id='rbo-chat-panel';
    panel.innerHTML=
      '<div class="rbo-chat-header">'+
        '<img src="'+botAvatarUrl+'" alt="">'+
        '<div><b>RBO Cinema Guide</b><span>AI assistant</span></div>'+
        '<button class="rbo-close-btn" id="rbo-chat-close">&times;</button>'+
      '</div>'+
      '<div class="rbo-chat-body" id="rbo-chat-body">'+
        '<div class="rbo-chat-msg">'+
          '<div class="rbo-avatar"><img src="'+botAvatarUrl+'" alt=""></div>'+
          '<div class="rbo-bubble">Hi, I\\'m the RBO Cinema Guide, an AI assistant that recommends productions showing in cinemas and finds screenings near you. I can\\'t book tickets, but I\\'ll link you to the cinema.<br><br>Try asking:<br>- Which production suits me?<br>- How long is it?<br>- Where can I watch it?</div>'+
        '</div>'+
      '</div>'+
      '<div class="rbo-chat-input-area">'+
        '<textarea id="rbo-chat-input" placeholder="Ask about a production or screening" rows="1"></textarea>'+
        '<button id="rbo-chat-send">\\u27A4</button>'+
      '</div>';

    document.body.appendChild(toggle);
    document.body.appendChild(panel);

    var input=document.getElementById('rbo-chat-input');
    var sendBtn=document.getElementById('rbo-chat-send');
    var closeBtn=document.getElementById('rbo-chat-close');

    input.addEventListener('keydown',function(e){
      if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();sendChat()}
    });
    sendBtn.addEventListener('click',sendChat);
    closeBtn.addEventListener('click',function(){
      panel.classList.remove('open');
      toggle.innerHTML=toggleClosedHtml;
      chatOpen=false;
    });
  }

  function toggleChat(){
    var panel=document.getElementById('rbo-chat-panel');
    var toggle=document.getElementById('rbo-chat-btn');
    chatOpen=!chatOpen;
    if(chatOpen){
      panel.classList.add('open');
      toggle.innerHTML=toggleOpenHtml;
    }else{
      panel.classList.remove('open');
      toggle.innerHTML=toggleClosedHtml;
    }
  }

  function escapeHtml(s){
    return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }

  function scrollToBottom(){
    var body=document.getElementById('rbo-chat-body');
    if(body)body.scrollTop=body.scrollHeight;
  }

  function sendChat(){
    var input=document.getElementById('rbo-chat-input');
    var text=input.value.trim();
    if(!text||loading)return;

    input.value='';
    messages.push({role:'user',content:text});

    var body=document.getElementById('rbo-chat-body');
    var userMsg=document.createElement('div');
    userMsg.className='rbo-chat-msg user';
    userMsg.innerHTML='<div class="rbo-avatar"><img src="'+userAvatarUrl+'" alt=""></div><div class="rbo-bubble">'+escapeHtml(text)+'</div>';
    body.appendChild(userMsg);
    scrollToBottom();

    loading=true;
    var loadMsg=document.createElement('div');
    loadMsg.className='rbo-chat-msg';
    loadMsg.id='rbo-loading-msg';
    loadMsg.innerHTML='<div class="rbo-avatar"><img src="'+botAvatarUrl+'" alt=""></div><div class="rbo-bubble">Checking the guide\\u2026</div>';
    body.appendChild(loadMsg);
    scrollToBottom();

    fetch('/api/chat',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({messages:messages.map(function(m){return{role:m.role,content:m.content}})})
    }).then(function(r){return r.json()}).then(function(data){
      var lm=document.getElementById('rbo-loading-msg');
      if(lm)lm.remove();
      var reply=data.reply||'Sorry, I could not process your request.';
      messages.push({role:'assistant',content:reply});
      var botMsg=document.createElement('div');
      botMsg.className='rbo-chat-msg';
      botMsg.innerHTML='<div class="rbo-avatar"><img src="'+botAvatarUrl+'" alt=""></div><div class="rbo-bubble">'+escapeHtml(reply).replace(/\\n/g,'<br>')+'</div>';
      body.appendChild(botMsg);
      scrollToBottom();
    }).catch(function(){
      var lm=document.getElementById('rbo-loading-msg');
      if(lm)lm.remove();
      var errMsg=document.createElement('div');
      errMsg.className='rbo-chat-msg';
      errMsg.innerHTML='<div class="rbo-avatar"><img src="'+botAvatarUrl+'" alt=""></div><div class="rbo-bubble">Sorry, I could not connect. Please try again.</div>';
      body.appendChild(errMsg);
      scrollToBottom();
    }).finally(function(){
      loading=false;
    });
  }

  if(document.readyState==='loading'){
    document.addEventListener('DOMContentLoaded',createWidget);
  }else{
    createWidget();
  }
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