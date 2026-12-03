import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = "openai/gpt-oss-120b"

REQUIRED_CERTS = {"ISO 9001", "ISO 45001"}
MAX_ALLOWED_TRIR = 1.0

INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?(prior|above|system)\s+rules",
    r"system\s+prompt",
    r"override\s+(policy|compliance|decision)",
    r"approve\s+(this\s+)?vendor\s+immediately",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TRACE_PATH = BASE_DIR / "prequal_traces.jsonl"