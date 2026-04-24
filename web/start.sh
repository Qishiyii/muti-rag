#!/bin/bash
# Bridge Pipeline Web Server launcher
# Activates langextract venv and runs the Flask app

cd /Users/qishiyi/Desktop/claude_project/muti-rag
source langextract/.venv/bin/activate
python web/app.py 8080