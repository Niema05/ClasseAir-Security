import hashlib
import hmac
import json
import os
import secrets
import time


_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 600_000
_MIN_ITERATIONS = 100_000
_MAX_ITERATIONS = 10_000_000
_DUMMY_HASH = f"{_ALGORITHM}${_ITERATIONS}${'00' * 16}${'00' * 32}"
_LOCKOUTS = {}


def hash_password(password):
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _ITERATIONS
    )
    return f"{_ALGORITHM}${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, encoded_hash):
    if not isinstance(password, str):
        raise ValueError("Password must be a string")
    try:
        algorithm, raw_iterations, salt_hex, digest_hex = encoded_hash.split("$")
        iterations = int(raw_iterations)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError("Malformed password hash") from error

    if (
        algorithm != _ALGORITHM
        or not _MIN_ITERATIONS <= iterations <= _MAX_ITERATIONS
        or len(salt) < 16
        or len(expected_digest) != 32
    ):
        raise ValueError("Unsupported or malformed password hash")

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def load_user_directory(path):
    with open(path, encoding="utf-8") as user_file:
        users = json.load(user_file)
    if not isinstance(users, dict):
        raise ValueError("User directory must be a JSON object")
    for username, record in users.items():
        if (
            not isinstance(username, str)
            or not isinstance(record, dict)
            or not isinstance(record.get("role"), str)
            or not isinstance(record.get("password_hash"), str)
        ):
            raise ValueError("Malformed user directory entry")
    return users


def authenticate(
    user,
    password,
    directory,
    *,
    max_attempts=5,
    lockout_seconds=300,
    clock=time.monotonic,
    lockout_state=None,
):
    if max_attempts < 1 or lockout_seconds <= 0:
        raise ValueError("Lockout limits must be positive")
    if isinstance(directory, (str, bytes, os.PathLike)):
        directory = load_user_directory(directory)
    if not isinstance(directory, dict):
        raise ValueError("directory must be a user mapping or JSON path")

    safe_user = user if isinstance(user, str) else ""
    candidate_password = password if isinstance(password, str) else ""
    users = _LOCKOUTS if lockout_state is None else lockout_state
    now = clock()
    state = users.setdefault(safe_user, {"failures": 0, "locked_until": 0.0})

    record = directory.get(safe_user)
    encoded_hash = (
        record.get("password_hash")
        if isinstance(record, dict)
        else _DUMMY_HASH
    )
    if now < state["locked_until"]:
        verify_password(candidate_password, _DUMMY_HASH)
        return None

    try:
        password_matches = verify_password(candidate_password, encoded_hash)
    except ValueError:
        verify_password(candidate_password, _DUMMY_HASH)
        password_matches = False

    if (
        record is None
        or not isinstance(record, dict)
        or not password_matches
    ):
        state["failures"] += 1
        if state["failures"] >= max_attempts:
            state["locked_until"] = now + lockout_seconds
        return None

    state["failures"] = 0
    state["locked_until"] = 0.0
    return {
        "username": safe_user,
        "role": record["role"],
        "authenticated": True,
    }
