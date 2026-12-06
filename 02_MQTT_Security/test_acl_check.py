import os
import tempfile
import unittest

from acl_check import is_allowed


ACL_FILE = os.path.join(os.path.dirname(__file__), "acl.conf")


class AclCheckTests(unittest.TestCase):
    def test_esp32_can_only_publish_in_its_room(self):
        self.assertTrue(is_allowed(
            ACL_FILE, "esp32_salle1", "write", "classeair/salle1/co2"
        ))
        self.assertTrue(is_allowed(
            ACL_FILE, "esp32_salle1", "write", "classeair/salle1/mesures"
        ))
        self.assertFalse(is_allowed(
            ACL_FILE, "esp32_salle1", "write", "classeair/salle2/co2"
        ))

    def test_python_service_can_read_measurements_but_not_publish_them(self):
        self.assertTrue(is_allowed(
            ACL_FILE, "python_service", "read", "classeair/+/mesures"
        ))
        self.assertFalse(is_allowed(
            ACL_FILE, "python_service", "write", "classeair/salle1/mesures"
        ))

    def test_global_subscription_and_unknown_user_are_denied(self):
        self.assertFalse(is_allowed(ACL_FILE, "esp32_salle1", "read", "#"))
        self.assertFalse(is_allowed(
            ACL_FILE, "unknown", "write", "classeair/salle1/co2"
        ))

    def test_application_accounts_have_only_intended_access(self):
        self.assertFalse(is_allowed(
            ACL_FILE, "streamlit_service", "write", "classeair/salle1/co2"
        ))
        self.assertFalse(is_allowed(
            ACL_FILE, "python_service", "write", "classeair/salle1/commande"
        ))
        self.assertTrue(is_allowed(
            ACL_FILE, "streamlit_service", "write",
            "classeair/salle1/commande",
        ))

    def test_unsupported_syntax_fails_explicitly(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as acl:
            acl.write("topic read #\n")
            acl.flush()
            with self.assertRaises(ValueError):
                is_allowed(acl.name, "user", "read", "#")


if __name__ == "__main__":
    unittest.main()
