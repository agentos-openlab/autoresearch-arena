#!/usr/bin/env python3
"""API-key redaction coverage for raw, escaped and percent-encoded echoes."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from urllib.parse import quote_from_bytes

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import arena  # noqa: E402


class RedactionTests(unittest.TestCase):
    def test_all_common_encodings_are_redacted(self):
        key = b"sk-abc-123"
        forms = {
            key,
            key.replace(b"\\", b"\\\\").replace(b'"', b'\\"'),
            b"".join(f"\\u{byte:04x}".encode() for byte in key),
            b"".join(f"\\u{byte:04X}".encode() for byte in key),
            quote_from_bytes(key, safe="").encode(),
            quote_from_bytes(key, safe="").encode().lower(),
            "".join(f"%{byte:02X}" for byte in key).encode(),
            "".join(f"%{byte:02x}" for byte in key).encode(),
        }
        for form in forms:
            line = b"echo Bearer " + form + b" end"
            redacted = arena._redact_api_key(line, key)
            self.assertNotIn(key, redacted)
            self.assertEqual(redacted, b"echo Bearer [redacted] end")

    def test_empty_key_is_noop(self):
        line = b"Bearer sk-abc-123"
        self.assertEqual(arena._redact_api_key(line, b""), line)

    def test_escaped_quote_and_backslash(self):
        key = b'sk-a"b\\c'
        escaped = key.replace(b"\\", b"\\\\").replace(b'"', b'\\"')
        line = b"prefix " + escaped + b" suffix"
        self.assertEqual(arena._redact_api_key(line, key), b"prefix [redacted] suffix")


if __name__ == "__main__":
    unittest.main()
