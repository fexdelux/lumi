import unittest

from types import SimpleNamespace

from common.correlation import (
    new_request_id,
    validate_request_id,
    request_context,
    request_id,
    matches_request,
)


class CorrelationTests(unittest.TestCase):

    def test_unique_id(self):
        self.assertNotEqual(
            new_request_id(),
            new_request_id(),
        )

    def test_valid_id(self):
        value = new_request_id()
        self.assertEqual(
            validate_request_id(value),
            value,
        )

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            validate_request_id("invalid")

    def test_context(self):
        value = new_request_id()
        context = request_context(value, "lumi-stt")
        self.assertEqual(
            context["lumi_request_id"], value
        )

    def test_matching_request(self):
        value = new_request_id()
        message = SimpleNamespace(
            context=request_context(value, "lumi-stt")
        )
        self.assertTrue(
            matches_request(message, value)
        )

    def test_other_request(self):
        message = SimpleNamespace(
            context=request_context(
                new_request_id(), "lumi-cli"
            )
        )
        self.assertFalse(
            matches_request(message, new_request_id())
        )

    def test_missing_context(self):
        self.assertIsNone(
            request_id(SimpleNamespace())
        )

    def test_missing_request(self):
        self.assertFalse(
            matches_request(
                SimpleNamespace(context={}), None
            )
        )
