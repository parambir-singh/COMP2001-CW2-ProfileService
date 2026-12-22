"""Environment-based configuration."""
import os

class Config:
    SECRET_KEY = os.getenv("JWT_SECRET", "")
    JWT_MINUTES = int(os.getenv("JWT_MINUTES", "30"))
    AUTH_URL = os.getenv(
        "AUTH_URL",
        "https://web.socem.plymouth.ac.uk/COMP2001/auth/api/users",
    )
    AUTH_TIMEOUT = int(os.getenv("AUTH_TIMEOUT", "8"))
    DB_SERVER = os.getenv("DB_SERVER", "dist-6-505.uopnet.plymouth.ac.uk")
    DB_NAME = os.getenv("DB_NAME", "")
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_TRUST_CERT = os.getenv("DB_TRUST_CERT", "yes")
    MAX_CONTENT_LENGTH = 16 * 1024
    RATELIMIT_ENABLED = True
    RATELIMIT_DEFAULT = "200 per hour"
    RATELIMIT_STORAGE_URI = "memory://"
    LOGIN_RATE_LIMIT = "5 per minute"
    RESTX_MASK_SWAGGER = False
