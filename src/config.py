import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = "openai/gpt-oss-120b"

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
MAX_ENRICHMENT_CHARS = 4000

MIN_QUALIFICATION_SCORE = 70
MAX_OUTREACH_WORDS = 160
MAX_REWRITE_ATTEMPTS = 2

TARGET_SECTORS = {
    "epc", "petrochemical", "oil & gas", "oil & energy",
    "industrial", "energy", "construction", "civil engineering",
    "utilities", "mining & metals", "infrastructure",
}

TARGET_REGIONS = {
    "saudi arabia", "ksa", "al jubail", "jubail", "dammam", "khobar",
    "al khobar", "eastern province", "yanbu", "riyadh", "jeddah",
    "neom", "tabuk", "ras al-khair", "jazan", "mecca", "makkah", "medina", "qiddiya",
}

FORBIDDEN_CLAIMS = (
    "guaranteed approval",
    "aramco endorsed",
    "100% risk-free",
    "lowest price guaranteed",
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_JSON_OUT = BASE_DIR / "outreach_queue.json"
DEFAULT_CSV_OUT = BASE_DIR / "outreach_queue.csv"