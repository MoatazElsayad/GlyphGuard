import json
from pathlib import Path
import tempfile
import unittest

from glyphguard.core.audit import AuditLogger
from glyphguard.core.command_parser import CommandDefinition
from glyphguard.core.permissions import PermissionValidator


class PermissionAndAuditTests(unittest.TestCase):
    def test_permission_validator_preapproves_non_required_command(self) -> None:
        validator = PermissionValidator()
        command = CommandDefinition(
            sequence="abc",
            action="show_popup",
            permission_required=False,
        )

        decision = validator.preapproved(command)

        self.assertTrue(decision.approved)
        self.assertEqual(decision.mode, "not_required")

    def test_permission_validator_remembers_allowed_action(self) -> None:
        validator = PermissionValidator()
        command = CommandDefinition(
            sequence="abc",
            action="show_popup",
            permission_required=True,
        )

        validator.remember_allowed(command)
        decision = validator.preapproved(command)

        self.assertTrue(decision.approved)
        self.assertEqual(decision.mode, "always_allow")

    def test_audit_logger_writes_jsonl_entry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.jsonl"
            logger = AuditLogger(path)

            logger.log("message_analyzed", {"risk_level": "LOW", "action": None})

            entries = path.read_text(encoding="utf-8").splitlines()

        self.assertEqual(len(entries), 1)
        entry = json.loads(entries[0])
        self.assertEqual(entry["event"], "message_analyzed")
        self.assertEqual(entry["risk_level"], "LOW")


if __name__ == "__main__":
    unittest.main()
