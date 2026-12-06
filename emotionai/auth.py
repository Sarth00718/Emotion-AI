"""Registration and login: Argon2id hashing, email validation, rate limiting."""
import hashlib
import re
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from email_validator import EmailNotValidError, validate_email
from pymongo.errors import DuplicateKeyError

from . import config
from .db import Database, utcnow

_hasher = PasswordHasher()  # Argon2id by default
_dummy_hash = _hasher.hash("timing-equaliser-not-a-real-password")
MAX_ATTEMPTS = 5
WINDOW = timedelta(minutes=15)
GENERIC_FAILURE = "Incorrect email or password."


class AuthError(Exception):
    """Message is safe to show to the user."""


def normalise_email(email: str) -> str:
    try:
        return validate_email(str(email).strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise AuthError("Enter a valid email address.")


def clean_name(name: str) -> str:
    name = " ".join(str(name).split())
    if not 2 <= len(name) <= 80:
        raise AuthError("Full name must be 2 to 80 characters.")
    return name


def password_strength(password: str):
    """Returns (score 0-4, label)."""
    score = sum([
        len(password) >= 8,
        len(password) >= 12,
        bool(re.search(r"[a-z]", password) and re.search(r"[A-Z]", password)),
        bool(re.search(r"\d", password) and re.search(r"[^A-Za-z0-9]", password)),
    ])
    return score, ["Very weak", "Weak", "Fair", "Good", "Strong"][score]


def register(db: Database, name: str, email: str, password: str, confirm: str):
    name = clean_name(name)
    email = normalise_email(email)
    if not 8 <= len(password) <= 128:
        raise AuthError("Password must be 8 to 128 characters.")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        raise AuthError("Password needs at least one letter and one number.")
    if password != confirm:
        raise AuthError("Passwords do not match.")
    try:
        result = db.users.insert_one({
            "name": name, "email": email, "password_hash": _hasher.hash(password),
            "created_at": utcnow(), "last_login": None, "preferences": dict(config.DEFAULT_PREFERENCES),
        })
    except DuplicateKeyError:
        raise AuthError("An account could not be created with these details.")
    return str(result.inserted_id)


def login(db: Database, email: str, password: str) -> str:
    try:
        email = normalise_email(email)
    except AuthError:
        raise AuthError(GENERIC_FAILURE)
    key = hashlib.sha256(email.encode()).hexdigest()
    # Record first, then count, so parallel requests cannot slip past the limit.
    db.attempts.insert_one({"key": key, "at": utcnow()})
    if db.attempts.count_documents({"key": key, "at": {"$gte": utcnow() - WINDOW}}) > MAX_ATTEMPTS:
        raise AuthError("Too many attempts. Try again in 15 minutes.")
    user = db.users.find_one({"email": email})
    try:
        _hasher.verify(user["password_hash"] if user else _dummy_hash, str(password)[:128])
    except (Argon2Error, InvalidHashError):
        raise AuthError(GENERIC_FAILURE)
    if not user:
        raise AuthError(GENERIC_FAILURE)
    changes = {"last_login": utcnow()}
    if _hasher.check_needs_rehash(user["password_hash"]):
        changes["password_hash"] = _hasher.hash(password)
    db.users.update_one({"_id": user["_id"]}, {"$set": changes})
    db.attempts.delete_many({"key": key})
    return str(user["_id"])
