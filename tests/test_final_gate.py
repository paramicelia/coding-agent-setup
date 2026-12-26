"""Checks the hook without a model: python3 -m unittest tests.test_final_gate"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "hooks/final_gate.py"
LOOK = "The mockup is ready.\n\nWhat you need to do: open http://127.0.0.1:8080/index.html and take a look"
TODO = "Done.\nWhat you need to do: "


def blocked(text, tools=(), active=False, entry="cli", attended="1"):
    """One whole turn: the prompt, the tool calls, the last reply. True = the agent is sent back to work."""
    env = {**os.environ, "TMPDIR": tempfile.mkdtemp(), "HOME": tempfile.mkdtemp(),
           "CLAUDE_CODE_ENTRYPOINT": entry, "CLAUDE_CODE_SESSION_ATTENDED": attended}
    env.pop("FINAL_GATE_FORCE", None)

    def run(mode, data):
        return subprocess.run([sys.executable, str(GATE), mode], input=json.dumps({"session_id": "s1", **data}),
                              capture_output=True, text=True, env=env).stdout
    run("reset", {"prompt": "x"})
    for name, command in tools:
        run("mark", {"tool_name": name, "tool_input": {"command": command}})
    return bool(run("stop", {"last_assistant_message": text, "stop_hook_active": active}))


class FinalGate(unittest.TestCase):
    def test_not_opened_is_blocked(self):
        self.assertTrue(blocked(LOOK))

    def test_opened_passes(self):
        for c in ('open "http://127.0.0.1:8080/index.html"', "cd /x && open -a 'Google Chrome' a.html", "for f in *.png; do open $f; done"):
            self.assertFalse(blocked(LOOK, [("Bash", c)]), c)
        self.assertFalse(blocked(LOOK, [("SendUserFile", "")]))

    def test_the_word_open_is_not_opening(self):
        for c in ("grep -n open file.py", "osascript -e 'display notification \"x\"'", "python3 -c 'open(1)'", "echo reopen /a"):
            self.assertTrue(blocked(LOOK, [("Bash", c)]), c)

    def test_only_once_per_turn(self):
        self.assertFalse(blocked(LOOK, active=True))

    def test_headless_is_silent(self):
        self.assertFalse(blocked(LOOK, entry="sdk-cli"))

    def test_nested_headless_inherits_the_desktop_tag(self):
        self.assertFalse(blocked(LOOK, entry="claude-desktop", attended="0"))

    def test_live_sessions_are_checked(self):
        for e in ("cli", "claude-desktop"):
            self.assertTrue(blocked(LOOK, entry=e), e)

    def test_steps_only_the_user_can_do_pass(self):
        for t in ("type the password and the 2FA code", "send me the code from the SMS", "say yes and I will deploy",
                  "read the draft and forward it to them"):
            self.assertFalse(blocked(TODO + t), t)

    def test_page_for_the_users_step_must_be_open(self):
        for t in ("log in at https://a.b/login", "make one test purchase: https://a.b/book", "go to https://a.b and press Pay"):
            self.assertTrue(blocked(TODO + t), t)

    def test_preview_link_must_be_open(self):
        self.assertTrue(blocked("Mockup: http://localhost:8080/m.html\nWhat you need to do: nothing"))

    def test_server_address_passes(self):
        for t in ("The server listens on http://localhost:3000, tests pass.\nWhat you need to do: nothing",
                  "The request from http://127.0.0.1:8080 now works."):
            self.assertFalse(blocked(t), t)

    def test_file_mention_passes(self):
        self.assertFalse(blocked("Fixed /a/b/index.html:12, tests are green.\nWhat you need to do: nothing"))

    def test_nothing_to_do_passes(self):
        self.assertFalse(blocked("The mockup index.html is open on your screen.\nWhat you need to do: nothing"))

    def test_long_report_passes(self):
        self.assertFalse(blocked("Done. " + "a " * 3000))

    def test_draft_for_someone_else_passes(self):
        self.assertFalse(blocked("Draft:\n```\nplease take a look at the page https://a.b\n```"))

    def test_garbage_input_is_silent(self):
        r = subprocess.run([sys.executable, str(GATE), "stop"], input="not json", capture_output=True, text=True)
        self.assertEqual("", r.stdout)


if __name__ == "__main__":
    unittest.main()
