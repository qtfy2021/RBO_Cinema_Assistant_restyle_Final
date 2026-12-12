"""Streamlit entry point: serves the cinema page as the main view with a chat assistant sidebar."""
import os
import sys
import socket
import threading
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import cinema_server

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
                   initial_sidebar_state="collapsed")

# Start background HTTP server for static files + /api/chat
if not cinema_server.isRunning():
    cinema_server.startServer()

# Hide all Streamlit chrome — the cinema page is the entire view
st.markdown("""
<style>
#MainMenu,footer,header[data-testid="stHeader"],[data-testid="stToolbar"],
[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{display:none !important}
.stApp{padding:0 !important;margin:0 !important;background:#fff !important}
.main,.block-container,[data-testid="stMain"],[data-testid="stMainBlockContainer"]{
  padding:0 !important;margin:0 !important;max-width:none !important}
section[data-testid="stMain"]{padding:0 !important}
</style>
""", unsafe_allow_html=True)

# Full-screen iframe: loads index.html which auto-routes to desktop/mobile
st.markdown("""
<iframe src="http://127.0.0.1:8765/index.html"
        style="position:fixed;top:0;left:0;width:100%;height:100vh;border:0;z-index:1"
        allow="fullscreen"></iframe>
""", unsafe_allow_html=True)
