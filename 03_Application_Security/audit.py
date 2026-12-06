import json
from datetime import datetime, timezone

from roles import has_permission


class AuditLog:
    def __init__(self, path=None, *, stream=None, clock=None):
        if path is not None and stream is not None:
            raise ValueError("Provide either path or stream, not both")
        self.path = path
        self.stream = stream
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def write(self, username, role, action, result):
        timestamp = self.clock()
        if not isinstance(timestamp, datetime):
            raise ValueError("audit clock must return a datetime")
        entry = {
            "timestamp": timestamp.astimezone(timezone.utc).isoformat(),
            "username": username,
            "role": role,
            "action": action,
            "result": result,
        }
        line = json.dumps(entry, ensure_ascii=False)
        if self.stream is not None:
            self.stream.write(line + "\n")
            self.stream.flush()
        else:
            with open(self.path or "audit.jsonl", "a", encoding="utf-8") as audit_file:
                audit_file.write(line + "\n")


def run_action(actor, action, fn, audit):
    username = actor.get("username") if isinstance(actor, dict) else None
    role = actor.get("role") if isinstance(actor, dict) else None
    authenticated = (
        isinstance(actor, dict) and actor.get("authenticated") is True
    )
    safe_username = username if isinstance(username, str) else "anonymous"
    safe_role = role if isinstance(role, str) else "unknown"
    safe_action = action if isinstance(action, str) else "unknown"

    if not authenticated or not has_permission(safe_role, safe_action):
        audit.write(safe_username, safe_role, safe_action, "denied")
        raise PermissionError("Action refused")
    try:
        result = fn()
    except Exception:
        audit.write(safe_username, safe_role, safe_action, "error")
        raise
    audit.write(safe_username, safe_role, safe_action, "ok")
    return result
