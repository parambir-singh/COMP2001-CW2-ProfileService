"""Strict validation of untrusted request data."""
import re
from .errors import ApiError

ROLES = ("Member", "Admin")
USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._'-]{1,48}[A-Za-z0-9]$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PLACE_RE = re.compile(r"^[^\W\d_][\w .'-]{0,59}$", re.UNICODE)

def clean_login(body):
    if not isinstance(body, dict):
        raise ApiError(400, "Send a JSON object.")
    email, password = body.get("email"), body.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        raise ApiError(400, "Email and password are required.")
    email = email.strip()
    if not email or not password or len(email) > 100 or len(password) > 200:
        raise ApiError(400, "Email or password is missing or too long.")
    return email, password

def clean_member(body, partial=False):
    if not isinstance(body, dict):
        raise ApiError(400, "Send a JSON object.")
    allowed = {"username", "email", "city", "country", "accountRole"}
    unknown = set(body) - allowed
    errors = {key: "Unknown field." for key in unknown}
    result = {}
    required = {"username", "email"} if not partial else set()
    for key in ("username", "email", "city", "country", "accountRole"):
        if key not in body:
            if key in required:
                errors[key] = "This field is required."
            continue
        value = body[key]
        if value is not None and not isinstance(value, str):
            errors[key] = "Must be text."
            continue
        value = value.strip() if isinstance(value, str) else None
        if key == "username" and not (value and len(value) <= 50 and USERNAME_RE.fullmatch(value)):
            errors[key] = "Use 3-50 letters, numbers, spaces or . _ ' -."
        elif key == "email" and not (value and len(value) <= 100 and EMAIL_RE.fullmatch(value)):
            errors[key] = "Enter a valid email address (maximum 100 characters)."
        elif key in ("city", "country") and value and (len(value) > 60 or not PLACE_RE.fullmatch(value)):
            errors[key] = "Use a valid place name of at most 60 characters."
        elif key == "accountRole" and value not in ROLES:
            errors[key] = "Role must be Member or Admin."
        result[key] = value
    if ("city" in result) != ("country" in result):
        errors["location"] = "City and country must be supplied together."
    if errors:
        raise ApiError(400, "Validation failed.", errors)
    return result

def clean_username(value):
    text = value.strip() if isinstance(value, str) else ""
    if not (3 <= len(text) <= 50 and USERNAME_RE.fullmatch(text)):
        raise ApiError(400, "Validation failed.", {"username": "Use 3-50 letters, numbers, spaces or . _ ' -."})
    return text

def clean_activity(body):
    if not isinstance(body, dict):
        raise ApiError(400, "Send a JSON object.")
    value = body.get("activityTypeId")
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ApiError(400, "activityTypeId must be a positive whole number.")
    return value
