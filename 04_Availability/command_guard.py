import math
import time

from policy_constants import (
    COMMAND_FUTURE_TOLERANCE_SECONDS,
    COMMAND_MAX_AGE_SECONDS,
    LOCAL_PRIORITY_SECONDS,
)


class CommandGuard:
    def __init__(
        self,
        max_age_seconds=COMMAND_MAX_AGE_SECONDS,
        future_tolerance_seconds=COMMAND_FUTURE_TOLERANCE_SECONDS,
        local_priority_seconds=LOCAL_PRIORITY_SECONDS,
        clock=time.time,
    ):
        self.max_age_seconds = max_age_seconds
        self.future_tolerance_seconds = future_tolerance_seconds
        self.local_priority_seconds = local_priority_seconds
        self._clock = clock
        self._seen = {}
        self._local_action_at = None

    def record_local_action(self, at=None):
        self._local_action_at = self._clock() if at is None else at

    def _purge(self, now):
        expiry = self.max_age_seconds + self.future_tolerance_seconds
        self._seen = {
            command_id: received_at
            for command_id, received_at in self._seen.items()
            if now - received_at <= expiry
        }

    def validate(
        self,
        command,
        *,
        now=None,
        clock_synced,
        measurement_valid,
    ):
        now = self._clock() if now is None else now
        self._purge(now)
        if not clock_synced:
            return False, "horloge non synchronisée"
        if not isinstance(command, dict):
            return False, "commande invalide"

        command_id = command.get("id")
        issued_at = command.get("timestamp")
        origin = command.get("origin")
        if not isinstance(command_id, str) or not command_id:
            return False, "identifiant invalide"
        if (
            not isinstance(issued_at, (int, float))
            or isinstance(issued_at, bool)
            or not math.isfinite(issued_at)
        ):
            return False, "horodatage invalide"
        if origin not in ("manual_remote", "auto"):
            return False, "origine refusée"
        if command_id in self._seen:
            return False, "commande rejouée"

        age = now - issued_at
        if age > self.max_age_seconds:
            return False, "commande expirée"
        if age < -self.future_tolerance_seconds:
            return False, "commande datée du futur"
        if origin == "auto" and not measurement_valid:
            return False, "mesure invalide pour une commande automatique"

        if self._local_action_at is not None:
            local_age = now - self._local_action_at
            if -self.future_tolerance_seconds <= local_age <= self.local_priority_seconds:
                return False, "priorité locale active"

        self._seen[command_id] = now
        return True, "commande acceptée"
