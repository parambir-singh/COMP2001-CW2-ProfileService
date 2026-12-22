"""Authenticator verification and short-lived local JWT authorisation."""
import datetime as dt
from functools import wraps
import jwt
import requests
from flask import current_app, g, request
from .errors import ApiError

def _authenticator_accepted(payload):
    # The university endpoint's live response contract must be confirmed.
    # This deliberately accepts only explicit success-shaped responses.
    if isinstance(payload, dict):
        value = payload.get("verified", payload.get("Verified", payload.get("success")))
        return value is True or str(value).lower() in ("true", "verified")
    if isinstance(payload, list):
        return len(payload) >= 2 and str(payload[0]).lower() == "verified" and str(payload[1]).lower() == "true"
    return False

def verify_credentials(email, password):
    try:
        response = requests.post(
            current_app.config["AUTH_URL"],
            json={"email": email, "password": password},
            timeout=current_app.config["AUTH_TIMEOUT"],
        )
    except requests.RequestException as exc:
        current_app.logger.warning("Authenticator request failed (%s)", type(exc).__name__)
        raise ApiError(502, "The university login service is unavailable.")
    if response.status_code != 200:
        return False
    try:
        return _authenticator_accepted(response.json())
    except ValueError:
        return False

def issue_token(member_id, role):
    now = dt.datetime.now(dt.timezone.utc)
    minutes = current_app.config["JWT_MINUTES"]
    claims = {
        "sub": str(member_id), "role": role, "iat": now,
        "exp": now + dt.timedelta(minutes=minutes),
    }
    token = jwt.encode(claims, current_app.config["SECRET_KEY"], algorithm="HS256")
    return token, minutes * 60

def require_auth(roles=None):
    def decorator(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            scheme, _, token = request.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "bearer" or not token:
                raise ApiError(401, "A Bearer token is required.")
            try:
                claims = jwt.decode(
                    token, current_app.config["SECRET_KEY"],
                    algorithms=["HS256"], options={"require": ["exp", "sub", "role"]},
                )
                g.user = {"memberId": int(claims["sub"]), "role": claims["role"]}
            except (jwt.PyJWTError, ValueError, TypeError):
                raise ApiError(401, "The token is invalid or expired.")
            if roles and g.user["role"] not in roles:
                raise ApiError(403, "Your role is not permitted to perform this action.")
            return func(*args, **kwargs)
        return wrapped
    return decorator

def ensure_self_or_admin(member_id):
    if g.user["role"] != "Admin" and g.user["memberId"] != member_id:
        raise ApiError(403, "You can only access your own profile.")
