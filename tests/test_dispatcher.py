import unittest

from glyphguard.actions.base import ActionResult
from glyphguard.core.dispatcher import Dispatcher


class FakeAction:
    def __init__(self) -> None:
        self.called = False

    def execute(self, context) -> ActionResult:
        self.called = True
        context.events.append("called")
        return ActionResult(success=True, message="done")


class FailingAction:
    def execute(self, context) -> ActionResult:
        raise RuntimeError("boom")


class FakeContext:
    def __init__(self) -> None:
        self.events = []


class DispatcherTests(unittest.TestCase):
    def test_known_command_calls_action(self) -> None:
        action = FakeAction()
        context = FakeContext()
        dispatcher = Dispatcher({"show_popup": action})

        result = dispatcher.dispatch("show_popup", context)

        self.assertTrue(action.called)
        self.assertEqual(context.events, ["called"])
        self.assertTrue(result.success)

    def test_unknown_command_does_nothing(self) -> None:
        context = FakeContext()
        dispatcher = Dispatcher({})

        with self.assertLogs("glyphguard.core.dispatcher", level="WARNING"):
            result = dispatcher.dispatch("unknown", context)

        self.assertFalse(result.success)
        self.assertEqual(context.events, [])

    def test_none_command_does_nothing(self) -> None:
        context = FakeContext()
        dispatcher = Dispatcher({})

        result = dispatcher.dispatch(None, context)

        self.assertIsNone(result)
        self.assertEqual(context.events, [])

    def test_action_failure_is_handled(self) -> None:
        context = FakeContext()
        dispatcher = Dispatcher({"fail": FailingAction()})

        with self.assertLogs("glyphguard.core.dispatcher", level="ERROR"):
            result = dispatcher.dispatch("fail", context)

        self.assertFalse(result.success)
        self.assertIn("failed", result.message)


if __name__ == "__main__":
    unittest.main()
