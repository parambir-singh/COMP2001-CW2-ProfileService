"""SQL Server adapter. User values are always passed as ODBC parameters."""
import re
from contextlib import contextmanager
from flask import current_app

try:
    import pyodbc
    IntegrityError = pyodbc.IntegrityError
    _DB_ERRORS = (pyodbc.Error,)
except ImportError:  # permits unit tests without the ODBC driver
    pyodbc = None
    class IntegrityError(Exception):
        pass
    _DB_ERRORS = (Exception,)

class DatabaseUnavailable(Exception):
    pass

class ConflictError(Exception):
    """A business rule raised by a stored procedure (for example, a city recorded under another country)."""

# Message raised by CW2.usp_Location_GetOrCreate via THROW 50001.
_LOCATION_CONFLICT = "already exists with a different country"

_PROC_NAME = re.compile(r"^usp_[A-Za-z]+_[A-Za-z]+$")

def _brace(value):
    return "{" + str(value).replace("}", "}}") + "}"

def _connect():
    if pyodbc is None:
        raise DatabaseUnavailable("pyodbc is not installed")
    cfg = current_app.config
    required = ("DB_NAME", "DB_USER", "DB_PASSWORD")
    if any(not cfg.get(key) for key in required):
        raise DatabaseUnavailable("Database configuration is incomplete")
    conn_str = (
        f"DRIVER={_brace(cfg['DB_DRIVER'])};"
        f"SERVER={cfg['DB_SERVER']};DATABASE={_brace(cfg['DB_NAME'])};"
        f"UID={_brace(cfg['DB_USER'])};PWD={_brace(cfg['DB_PASSWORD'])};"
        f"Encrypt=yes;TrustServerCertificate={cfg['DB_TRUST_CERT']};"
        "Connection Timeout=10;"
    )
    try:
        return pyodbc.connect(conn_str, autocommit=False)
    except _DB_ERRORS as exc:
        current_app.logger.error("SQL Server connection failed (%s)", type(exc).__name__)
        raise DatabaseUnavailable() from exc

@contextmanager
def transaction():
    conn = _connect()
    try:
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _execute(cursor, statement, args=()):
    try:
        cursor.execute(statement, args)
    except _DB_ERRORS as exc:
        if _LOCATION_CONFLICT in str(exc):
            raise ConflictError() from exc
        raise

def run_proc(cursor, name, **params):
    if not _PROC_NAME.fullmatch(name):
        raise ValueError("Invalid stored procedure identifier")
    if params:
        assignments = ", ".join(f"@{key} = ?" for key in params)
        statement = f"EXEC CW2.{name} {assignments}"
        _execute(cursor, statement, tuple(params.values()))
    else:
        _execute(cursor, f"EXEC CW2.{name}")
    if cursor.description is None:
        return []
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]
