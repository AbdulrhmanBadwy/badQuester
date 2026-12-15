"""Phase 8 tests: QLocalServer SingleInstanceGuard handoff, lifecycle, and per-user key scoping."""

from __future__ import annotations

import unittest
import uuid

from src.ui_shared.app_identity import single_instance_key
from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication, pump_until

if HAS_PYSIDE6:
    from src.ui_qt.single_instance import SingleInstanceGuard


class TestQtSingleInstance(unittest.TestCase):
    """Verifies QLocalServer single-instance focus forwarding and clean socket teardown."""

    def setUp(self) -> None:
        if not HAS_PYSIDE6:
            self.skipTest("PySide6-Essentials is not installed")
        self.qapp = ensure_qapplication()

    def test_secondary_forwards_activation_to_primary_and_cleanup_releases_key(self) -> None:
        key = f"AbdulrhmanBadwy.badQuester.test.{uuid.uuid4().hex[:10]}"
        primary = SingleInstanceGuard(key=key, mutex_name=None)
        secondary = SingleInstanceGuard(key=key, mutex_name=None)
        activations: list[int] = []
        primary.activated.connect(lambda: activations.append(1))

        try:
            # No server yet -> forward_to_primary returns False, listen succeeds
            self.assertFalse(primary.forward_to_primary(timeout_ms=100))
            self.assertTrue(primary.listen())
            self.assertTrue(primary.is_listening)

            # Second guard connects and triggers primary.activated
            self.assertTrue(secondary.forward_to_primary(timeout_ms=500))
            received = pump_until(lambda: len(activations) == 1, timeout_s=2.0)
            self.assertTrue(received, "Primary SingleInstanceGuard did not emit activated")

            # A third launch also activates the same primary
            self.assertTrue(secondary.forward_to_primary(timeout_ms=500))
            received2 = pump_until(lambda: len(activations) == 2, timeout_s=2.0)
            self.assertTrue(received2, "Primary did not emit second activation")
        finally:
            secondary.close()
            primary.close()
            self.qapp.processEvents()

        # After primary closes, a new guard sees no running instance and can listen cleanly
        restarted = SingleInstanceGuard(key=key, mutex_name=None)
        try:
            self.assertFalse(restarted.forward_to_primary(timeout_ms=100))
            self.assertTrue(restarted.listen())
        finally:
            restarted.close()
            self.qapp.processEvents()

    def test_per_user_single_instance_keys_are_isolated(self) -> None:
        k_alice = single_instance_key("alice")
        k_bob = single_instance_key("bob")
        self.assertNotEqual(k_alice, k_bob)
        self.assertEqual(k_alice, single_instance_key("alice"))
        self.assertTrue(k_alice.startswith("AbdulrhmanBadwy.badQuester."))


if __name__ == "__main__":
    unittest.main()
