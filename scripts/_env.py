"""Load keys from a .env in the skill folder or the current folder. The environment always wins. Never prints values."""
import os, re, sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent

def load_env():
    for f in (SKILL_DIR / ".env", Path.cwd() / ".env"):
        if not f.is_file():
            continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Z0-9_]+)\s*=\s*(.*?)\s*$", line)
            if not m or os.environ.get(m.group(1)):
                continue
            v = m.group(2).strip("'\"")
            if v and not re.search(r"your-|here$", v, re.I):
                os.environ[m.group(1)] = v

load_env()

# Windows consoles default to cp1252: print arrows and Hebrew safely instead of crashing.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
