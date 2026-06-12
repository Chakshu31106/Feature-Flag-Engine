import os
from dotenv import load_dotenv

load_dotenv()


_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATABASE_PATH: str = os.getenv("DATABASE_PATH") or os.path.join(
    _BACKEND_DIR, "data", "flags.db"
)
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))
API_KEY: str = os.getenv("API_KEY", "dev-secret-key")

APP_NAME: str = "Feature Flag & Config Engine"
APP_VERSION: str = "0.1.0"