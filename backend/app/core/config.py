import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# On Vercel the deployed files are read-only, so the bundled knowledge base is copied to /tmp, where ChromaDB and
# SQLite can write. The copy lives as long as the function instance: logs and admin answers are not permanent there.
if os.getenv("VERCEL") and not os.getenv("DATA_DIR"):
    _tmp = Path("/tmp/isdic_data")
    if not (_tmp / "chroma").exists():
        shutil.copytree(BASE_DIR / "data", _tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("eval", "app.db"))
    os.environ["DATA_DIR"] = str(_tmp)

# DATA_DIR can point at a throw-away copy so tests and experiments never touch the live data (see app/core/isolation.py)
DATA_DIR = Path(os.getenv("DATA_DIR") or BASE_DIR / "data")
RAW_PAGES = DATA_DIR / "raw" / "pages.jsonl"
CHROMA_DIR = DATA_DIR / "chroma"
DB_PATH = DATA_DIR / "app.db"
EVAL_DIR = BASE_DIR / "data" / "eval"  # always the live folder, so results survive isolated runs
DEMO_DIR = DATA_DIR / "demo"

SITE_URL = os.getenv("SITE_URL", "https://isdic.in")
MAX_PAGES = int(os.getenv("MAX_PAGES", "80"))

# Any OpenAI-compatible provider works (report Section 3.5). Default: hosted gpt-oss-20b on Groq (report Section 5.3);
# local alternative: qwen2.5:3b on Ollama. OPENROUTER_API_KEY is still accepted for old .env files.
LLM_API_KEY = os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
LLM_MIN_INTERVAL = float(os.getenv("LLM_MIN_INTERVAL", "3.5"))
# "low" | "medium" | "high" for reasoning models such as gpt-oss; set empty for providers that reject it
LLM_REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "low")
# Strict JSON mode for structured prompts (report Table 5.1). Providers that reject response_format are detected
# automatically and the call is repeated without it, so this is safe to leave on.
LLM_JSON_MODE = os.getenv("LLM_JSON_MODE", "true").lower() == "true"
# Seconds to wait for one reply; local models on a CPU can be slow
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "600"))
# Longest wait (s) the LLM layer accepts when a provider says "rate limited, retry in N s". Longer waits fail at once
# with HTTP 503 instead; keep this well under the platform's request limit when serverless (Vercel: 300 s).
LLM_MAX_WAIT = float(os.getenv("LLM_MAX_WAIT", "600"))
# Evaluation judge (scripts/evaluate.py). Empty = same provider/model as the generator.
# E.g. generate with local Ollama but judge with Groq gpt-oss-20b, as in the report.
JUDGE_BASE_URL = os.getenv("JUDGE_BASE_URL", "")
JUDGE_API_KEY = os.getenv("JUDGE_API_KEY", "")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "")
EMBED_MODEL = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
# "auto": Sentence-Transformers if installed, else the same model in ONNX; or force "sentence-transformers" / "onnx"
EMBED_BACKEND = os.getenv("EMBED_BACKEND", "auto")
ONNX_MODEL_DIR = Path(os.getenv("ONNX_MODEL_DIR") or BASE_DIR / "models" / "all-MiniLM-L6-v2")

MAX_DISTANCE = float(os.getenv("MAX_DISTANCE", "0.65"))  # theta_d in Eq. (4.1)
CHAT_K = int(os.getenv("CHAT_K", "4"))  # k for the chatbot's default retrieval
FILTERED_K = int(os.getenv("FILTERED_K", "6"))  # k for metadata-filtered member/event questions
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change-me")
MEMORY_TURNS = int(os.getenv("MEMORY_TURNS", "6"))  # conversation memory, in turns (report Table 5.1)
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
