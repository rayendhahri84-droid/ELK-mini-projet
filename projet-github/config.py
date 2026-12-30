"""Central configuration loaded from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ES_HOST = os.getenv("ELASTICSEARCH_HOST", "https://elasticsearch:9200")
ES_INDEX = os.getenv("ELASTICSEARCH_INDEX", "logs-*")
ES_USER = os.getenv("ELASTIC_USER", "elastic")
ES_PASSWORD = os.getenv("ELASTIC_PASSWORD", "")
ES_CA_CERTS = os.getenv(
    "ELASTICSEARCH_CA_CERTS",
    str(Path(__file__).resolve().parent / "certs" / "ca.crt"),
)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
MONGO_DB = os.getenv("MONGO_DB", "elk_monitoring")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
WATCHED_FOLDER = os.getenv("WATCHED_FOLDER", "/app/watched")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))
CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))
