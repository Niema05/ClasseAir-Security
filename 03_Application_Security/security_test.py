import unittest
import io
import json

from audit import AuditLog, run_action
from auth import authenticate, hash_password, verify_password
from roles import ACTION_NAMES, has_permission


class AuthenticationTests(unittest.TestCase):
    def test_password_hash_verifies_only_matching_password(self):
        encoded_hash = hash_password("example-test-password")
        self.assertTrue(verify_password("example-test-password", encoded_hash))
        self.assertFalse(verify_password("incorrect-password", encoded_hash))

    def test_malformed_hash_is_rejected(self):
        with self.assertRaises(ValueError):
            verify_password("password", "not-a-valid-hash")


class RoleTests(unittest.TestCase):
    def test_teacher_cannot_execute_any_admin_action(self):
        for action in ("view_audit_log", "configure_system", "manage_users"):
            with self.subTest(action=action):
                self.assertFalse(has_permission("teacher", action))

    def test_admin_can_manage_users(self):
        self.assertTrue(has_permission("admin", "manage_users"))

    def test_roles_and_actions_default_to_deny(self):
        self.assertEqual(
            set(ACTION_NAMES),
            {
                "view_dashboard",
                "view_measurements",
                "send_led_command",
                "view_audit_log",
                "configure_system",
                "manage_users",
            },
        )
        self.assertFalse(has_permission("unknown", "view_dashboard"))
        self.assertFalse(has_permission("admin", "unknown"))


class AuthenticationFlowTests(unittest.TestCase):
    def test_unknown_user_is_rejected(self):
        self.assertIsNone(authenticate(
            "unknown", "candidate-password", {}, lockout_state={}
        ))

    def test_lockout_expires_using_injected_clock(self):
        now = [100.0]
        lockouts = {}
        directory = {
            "teacher": {
                "role": "teacher",
                "password_hash": hash_password("correct-password"),
            }
        }
        args = {
            "max_attempts": 2,
            "lockout_seconds": 10,
            "clock": lambda: now[0],
            "lockout_state": lockouts,
        }
        self.assertIsNone(authenticate("teacher", "wrong", directory, **args))
        self.assertIsNone(authenticate("teacher", "wrong", directory, **args))
        self.assertIsNone(authenticate(
            "teacher", "correct-password", directory, **args
        ))
        now[0] = 111
        self.assertEqual(
            authenticate("teacher", "correct-password", directory, **args),
            {
                "username": "teacher",
                "role": "teacher",
                "authenticated": True,
            },
        )


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.audit = AuditLog(stream=self.stream)

    def test_each_denied_admin_action_is_logged(self):
        teacher = {
            "username": "teacher-one",
            "role": "teacher",
            "authenticated": True,
        }
        for action in ("view_audit_log", "configure_system", "manage_users"):
            with self.subTest(action=action):
                with self.assertRaises(PermissionError):
                    run_action(teacher, action, lambda: self.fail("must not run"), self.audit)
        entries = [json.loads(line) for line in self.stream.getvalue().splitlines()]
        self.assertEqual([entry["result"] for entry in entries], ["denied"] * 3)

    def test_unknown_role_action_and_unauthenticated_actor_are_denied(self):
        for actor, action in (
            ({"username": "x", "role": "unknown", "authenticated": True}, "view_dashboard"),
            ({"username": "x", "role": "admin", "authenticated": True}, "unknown"),
            (None, "view_dashboard"),
        ):
            with self.subTest(actor=actor, action=action):
                with self.assertRaises(PermissionError):
                    run_action(actor, action, lambda: None, self.audit)

    def test_allowed_action_runs_and_is_logged(self):
        actor = {
            "username": "teacher-one",
            "role": "teacher",
            "authenticated": True,
        }
        self.assertEqual(run_action(actor, "send_led_command", lambda: "sent", self.audit), "sent")
        entry = json.loads(self.stream.getvalue().splitlines()[0])
        self.assertEqual(entry["result"], "ok")

    def test_log_never_contains_password_token_or_exception_text(self):
        actor = {
            "username": "teacher-one",
            "role": "teacher",
            "authenticated": True,
        }
        with self.assertRaisesRegex(RuntimeError, "password"):
            run_action(
                actor,
                "send_led_command",
                lambda: (_ for _ in ()).throw(
                    RuntimeError("password=hidden token=hidden")
                ),
                self.audit,
            )
        content = self.stream.getvalue()
        self.assertNotIn("hidden", content)
        self.assertNotIn("password", content)
        self.assertNotIn("token", content)
        self.assertEqual(json.loads(content)["result"], "error")

    def test_unauthenticated_refusal_is_logged(self):
        with self.assertRaises(PermissionError):
            run_action(None, "configure_system", lambda: None, self.audit)
        self.assertEqual(
            json.loads(self.stream.getvalue())["result"], "denied"
        )
    def test_unknown_role_is_denied(self):
        self.assertFalse(has_permission("unknown", "view_dashboard"))


if __name__ == "__main__":
    unittest.main()
