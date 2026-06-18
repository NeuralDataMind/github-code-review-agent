from pathlib import Path


# Root folder of the agent project
AGENT_ROOT = Path(__file__).resolve().parent


# Local data storage
DATA_DIR = AGENT_ROOT / "data"

SQLITE_DIR = DATA_DIR / "sqlite"
VECTOR_DIR = DATA_DIR / "vectors"


# Database paths
SQLITE_DB_PATH = SQLITE_DIR / "code_index.sqlite"

CHROMA_PERSIST_DIR = VECTOR_DIR / "chroma"
CHROMA_COLLECTION_NAME = "code_chunks"


# Supported source code extensions
SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".go",
    ".rs",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".cs",
    ".php",
    ".rb",
}


# Folders/files to ignore while scanning projects
IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    "target",
    "out",
    "coverage",
}


IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
}


# Chunking limits
MAX_FILE_CHUNK_LINES = 200
MAX_SYMBOL_CHUNK_LINES = 120
MAX_WINDOW_LINES = 120
LEADING_COMMENT_LINES = 3


# Retrieval limits
MAX_TOOL_CALLS = 2
MAX_RESULTS_PER_TOOL = 5
MAX_TOTAL_CONTEXT_CHARS = 12_000


# LLM models
CHAT_MODEL = "gemini-3.5-flash"
GROQ_CHAT_MODEL = "llama-3.1-8b-instant"
EMBEDDING_MODEL = "models/gemini-embedding-001"


def ensure_data_dirs() -> None:
    """
    Creates required local storage folders.
    """
    SQLITE_DIR.mkdir(parents=True, exist_ok=True)
    VECTOR_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)

PRIMARY_LLM_PROVIDER = "gemini"
FALLBACK_LLM_PROVIDER = "groq"