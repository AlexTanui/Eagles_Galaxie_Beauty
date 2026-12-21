import os

# Comma-separated list of origins allowed to call the API (the Next.js app).
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

# Claude model used for explanations and the shade assistant chat.
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")

# Set to "0" to skip Claude entirely (tests, offline dev). The app then falls
# back to template explanations and the chat endpoint returns 503.
AI_ENABLED = os.getenv("AI_ENABLED", "1") != "0"

# Uploaded selfies larger than this are rejected.
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))

# SQLite file holding sessions and results (derived numbers only, never photos).
# On Vercel only /tmp is writable, and it is per instance (see docs/deployment.md).
_DEFAULT_DB = (
    "/tmp/eagle.db"
    if os.getenv("VERCEL")
    else os.path.join(os.path.dirname(__file__), "..", "..", "data", "eagle.db")
)
DATABASE_PATH = os.getenv("DATABASE_PATH", _DEFAULT_DB)

# Results are deleted automatically after this many hours.
RESULT_TTL_HOURS = float(os.getenv("RESULT_TTL_HOURS", str(24 * 7)))
