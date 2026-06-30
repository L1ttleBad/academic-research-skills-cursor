"""Unit tests for the ARS Cursor write-scope guard.

Run: python3 -m pytest .cursor/hooks/tests -q
 or: python3 .cursor/hooks/tests/test_write_scope_guard.py   (self-running, no pytest needed)
"""

import importlib.util
import json
import os
import sys
import tempfile
import unittest

HOOK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "ars_guard", os.path.join(HOOK_DIR, "ars_write_scope_guard.py"))
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp()
        self.adapter = os.path.join(self.ws, ".cursor", "skills", "academic-research-suite")
        os.makedirs(self.adapter, exist_ok=True)

    def _payload(self, path, tool="Write", shape="top", **extra):
        p = {"tool_name": tool, "cwd": self.ws}
        if shape == "top":
            p["file_path"] = path
        elif shape == "nested":
            p["input"] = {"path": path}
        elif shape == "args":
            p["args"] = {"target_file": path}
        p.update(extra)
        return p

    def _eval(self, payload):
        return guard.evaluate(payload, self.ws, self.adapter, None)

    def _set_marker(self, globs, label="test"):
        os.makedirs(os.path.join(self.ws, ".ars"), exist_ok=True)
        with open(os.path.join(self.ws, ".ars", "active_scope.json"), "w") as f:
            json.dump({"allowed_write_globs": globs, "label": label}, f)

    # --- infra self-protection ---
    def test_denies_skill_md(self):
        d = self._eval(self._payload(
            os.path.join(self.adapter, "SKILL.md")))
        self.assertEqual(d["decision"], "deny")

    def test_denies_adapter_cursor_layer(self):
        d = self._eval(self._payload(
            os.path.join(self.adapter, "cursor", "agents", "x.md")))
        self.assertEqual(d["decision"], "deny")

    def test_denies_hook_script(self):
        d = self._eval(self._payload(
            os.path.join(self.ws, ".cursor", "hooks", "ars_write_scope_guard.py")))
        self.assertEqual(d["decision"], "deny")

    def test_denies_hooks_json(self):
        d = self._eval(self._payload(os.path.join(self.ws, ".cursor", "hooks.json")))
        self.assertEqual(d["decision"], "deny")

    def test_allows_ordinary_manuscript_no_marker(self):
        d = self._eval(self._payload(os.path.join(self.ws, "paper", "draft.md")))
        self.assertEqual(d["decision"], "passthrough")

    # --- phase fence ---
    def test_fence_denies_out_of_scope(self):
        self._set_marker(["phase4_*/**"])
        d = self._eval(self._payload(os.path.join(self.ws, "phase6_revision", "x.md")))
        self.assertEqual(d["decision"], "deny")

    def test_fence_allows_in_scope(self):
        self._set_marker(["phase4_*/**"])
        d = self._eval(self._payload(os.path.join(self.ws, "phase4_drafting", "draft.md")))
        self.assertEqual(d["decision"], "passthrough")

    def test_fence_allows_bookkeeping_dir(self):
        self._set_marker(["phase4_*/**"])
        d = self._eval(self._payload(os.path.join(self.ws, ".ars", "active_scope.json")))
        self.assertEqual(d["decision"], "passthrough")

    def test_fence_denies_escape(self):
        self._set_marker(["phase4_*/**"])
        d = self._eval(self._payload(os.path.join(self.ws, "..", "outside.md")))
        self.assertEqual(d["decision"], "deny")

    def test_no_fence_allows_anywhere(self):
        d = self._eval(self._payload(os.path.join(self.ws, "phase6_revision", "x.md")))
        self.assertEqual(d["decision"], "passthrough")

    # --- schema tolerance / fail-open ---
    def test_nested_shape_recognized(self):
        d = self._eval(self._payload(os.path.join(self.adapter, "SKILL.md"), shape="nested"))
        self.assertEqual(d["decision"], "deny")

    def test_args_shape_recognized(self):
        d = self._eval(self._payload(os.path.join(self.adapter, "SKILL.md"), shape="args"))
        self.assertEqual(d["decision"], "deny")

    def test_unknown_shape_fails_open(self):
        d = self._eval({"tool_name": "Write", "cwd": self.ws, "mystery": {"q": 1}})
        self.assertEqual(d["decision"], "passthrough")
        self.assertTrue(d.get("no_path_advisory"))

    def test_non_write_tool_passthrough(self):
        d = self._eval({"tool_name": "Read", "cwd": self.ws, "file_path": "/x"})
        self.assertEqual(d["decision"], "passthrough")

    def test_non_dict_payload_passthrough(self):
        self.assertEqual(guard.evaluate([], self.ws, self.adapter)["decision"], "passthrough")

    # --- render contract ---
    def test_render_deny(self):
        out = guard.render({"decision": "deny", "reason": "nope"})
        self.assertEqual(json.loads(out)["permission"], "deny")

    def test_render_passthrough_empty(self):
        self.assertEqual(guard.render({"decision": "passthrough"}), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
