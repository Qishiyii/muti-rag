#!/Users/qishiyi/Desktop/claude_project/muti-rag/langextract/.venv/bin/python
import os
import sys
from pathlib import Path

# Activate venv properly
activate_this = Path(__file__).parent / "activate_this.py"
exec(open(activate_this).read())

# Change to project root
os.chdir("/Users/qishiyi/Desktop/claude_project/muti-rag")

# Load .env
from dotenv import load_dotenv
load_dotenv(".env")

# Run app
from web import app
app.run(host="0.0.0.0", port=8080, debug=True)