"""Shared settings for the ingestion scripts: read NAR/.env without extra dependencies."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_env(path=None):
    """Parse KEY=VALUE lines of .env (falls back to .env.example). Values are never printed."""
    path = path or os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        path = os.path.join(ROOT, ".env.example")
    env = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    # real environment variables win (handy for CI or a one-off override)
    for key in list(env):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return env
