"""
Central configuration for the dispute-resolution pipeline.
"""
import os

# --- LLM Settings ---
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
MOCK_MODE = ANTHROPIC_API_KEY is None  # auto-fallback if no key is present
MODEL_NAME = "claude-sonnet-4-6"
MAX_TOKENS = 1024

# --- Business Thresholds (drive the human-in-the-loop decision) ---
AUTO_RESOLVE_CONFIDENCE_THRESHOLD = 0.85   # below this -> route to human
AUTO_RESOLVE_MAX_CASE_VALUE = 500.00       # above this -> route to human regardless of confidence

# --- RAG Settings ---
TOP_K_RULES = 3  # how many rule snippets to retrieve per case

# --- Paths ---
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RULES_FILE = os.path.join(DATA_DIR, "visa_core_rules.json")
SAMPLE_CASES_FILE = os.path.join(DATA_DIR, "sample_cases.json")
