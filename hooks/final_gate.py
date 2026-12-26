#!/usr/bin/env python3
"""Claude Code hook: the agent asks the user to look at something it has not opened -> send it back to work, once.

Modes, one per hook event:
  reset  UserPromptSubmit  a new turn starts, forget what was shown
  mark   PreToolUse        remember that something was put on the user's screen
  stop   Stop              read the last reply and decide

Silent when nobody is at the screen (headless runs), when there is nothing to open (a code to send, a message to
forward), and on the second pass of the same turn. If the page needs a login or a payment, the agent opens it and
leaves that step to the user. Any error means "let it pass". Off switch: an empty file ~/.claude/.finalgate-off

English version of the hook I use in Russian. `open` is the macOS command; change SHOW for another system.
"""
import json, os, re, sys, tempfile

# what counts as showing: the real `open` command, not the word "open" in a grep
SHOW = re.compile(r"(?:^|[;&|(\n]|\bdo|\bthen)\s*(?:/usr/bin/)?open\s+(?:-\w+\s+(?:\"[^\"]*\"\s+)?)*[\"'$/~.\w]|osascript[^\n]*(activate|open location|\bopen\b)")
TOOLS = ("SendUserFile", "show_pane", "preview_start", "open_application", "tabs_select")
LOOK = re.compile(r"\b(look at|take a look|have a look|check out|open (?:the|this|it|https?:|/|~)|go through|walk through|refresh the (?:page|tab))", re.I)
VISIT = re.compile(r"\b(go to|log ?in|sign ?in|buy|pay|click|press|make (?:a|one) (?:\w+ )?purchase)\b", re.I)
THING = re.compile(r"\b(tab|page|mock-?up|card|picture|image|clip|video|site|spreadsheet|slide|deck)s?\b", re.I)
LINK = re.compile(r"https?://[^\s)>`\"]+|localhost:\d+|(?:/|~/)[^\s`\"]+\.(?:html?|pdf|png|jpe?g|mp4|mov|gif|xlsx|docx)\b", re.I)
PREVIEW = re.compile(r"https?://(localhost|127\.0\.0\.1)", re.I)
READY = re.compile(r"\b(mock-?up|preview|demo|page|site|link|option|version|landing)s?\b", re.I)
SEND = re.compile(r"\b(forward|send|pass (?:it|this) on)\b", re.I)
YOURS = re.compile(r"(what you need to do|needed from you)(.*)$", re.I | re.S)


def state(sid, kind):
    d = os.path.join(tempfile.gettempdir(), "final_gate")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, re.sub(r"[^\w-]", "", sid or "x")[:60] + "." + kind)


def asks_to_look(text):
    """The line that asks the user to look at something or go somewhere. Drafts for other people are skipped."""
    own = re.sub(r"```.*?```", "", text, flags=re.S)
    m = YOURS.search(own)
    for line in (m.group(2) if m else own).splitlines():
        if SEND.search(line):
            continue
        if LOOK.search(line) and (THING.search(line) or LINK.search(own)) or VISIT.search(line) and LINK.search(own):
            return line.strip()[:160]
    for line in own.splitlines():
        if PREVIEW.search(line) and READY.search(line):
            return line.strip()[:160]
    return ""


def main():
    mode, d = sys.argv[1], json.load(sys.stdin)
    shown = state(d.get("session_id"), "shown")
    if mode == "reset":
        if os.path.exists(shown):
            os.remove(shown)
    elif mode == "mark":
        name = d.get("tool_name", "")
        if name.endswith(TOOLS) or name == "Bash" and SHOW.search((d.get("tool_input") or {}).get("command", "")):
            open(shown, "w").write("1")
    elif mode == "stop":
        # a nested `claude -p` inherits the desktop session's tag, so check ATTENDED too: 0 = nobody at the screen
        e = os.environ
        headless = (e.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk") or e.get("CLAUDE_CODE_SESSION_ATTENDED") == "0") and not e.get("FINAL_GATE_FORCE")
        if headless or d.get("stop_hook_active") or os.path.exists(os.path.expanduser("~/.claude/.finalgate-off")) or os.path.exists(shown):
            return
        line = asks_to_look(d.get("last_assistant_message") or "")
        if line:
            print(json.dumps({"decision": "block", "reason": (
                f"You ask the user to look at this: \"{line}\", but you have not put it on the screen. Open that page or file for them: "
                "`open \"<file or URL>\"`, and if there are several versions, open all of them. If it cannot be opened (no file, no network, "
                "login needed), say so, and open nothing else instead. Leave the login, payment or purchase itself to the user. Then give the "
                "final reply, no longer than before, without mentioning this check. Money, messages to people, production and deletion still "
                "wait for the user's yes.")}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
