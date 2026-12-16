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
settings = Path(".env")
mode = os.getenv("VALIDATOR")
if not mode and settings.exists():
    mode = next(
        (
            line.split("=", 1)[1].strip().strip("\"'")
            for line in settings.read_text(encoding="utf8").splitlines()
            if line.startswith("VALIDATOR=")
        ),
        "docker",
    )
if mode != "github":
    subprocess.run(["docker", "compose", "build"], check=True)
subprocess.run(
    [python, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8765"],
    check=True,
)
