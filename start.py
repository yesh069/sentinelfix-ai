"""Bootstrap the local console from an unpacked release."""

import os
import subprocess
import sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
python = Path(".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
if not python.exists():
    subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
subprocess.run([python, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
subprocess.run(["docker", "compose", "build"], check=True)
subprocess.run(
    [python, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8765"],
    check=True,
)
