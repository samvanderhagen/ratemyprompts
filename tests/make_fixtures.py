"""Generate SYNTHETIC Claude Code transcripts for tests and the sample report.

Nothing here comes from a real session. Run: python tests/make_fixtures.py
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).parent / "fixtures" / "projects"


class Builder:
    def __init__(self, sid: str, start: datetime, cwd: str = "/work/demo-app"):
        self.sid, self.t, self.cwd, self.recs, self.n = sid, start, cwd, [], 0

    def _tick(self, minutes: float = 1) -> str:
        self.t += timedelta(minutes=minutes)
        return self.t.isoformat().replace("+00:00", "Z")

    def human(self, text: str, minutes: float = 1):
        self.recs.append({"type": "user", "sessionId": self.sid, "cwd": self.cwd, "timestamp": self._tick(minutes),
                          "origin": {"kind": "human"}, "turnOrigin": "human", "promptSource": "typed",
                          "message": {"role": "user", "content": text}})
        return self

    def reminder(self):
        self.recs.append({"type": "user", "sessionId": self.sid, "isMeta": True, "timestamp": self._tick(0),
                          "message": {"role": "user", "content": "<system-reminder>injected</system-reminder>"}})
        return self

    def say(self, text: str = "OK.", *tools: tuple[str, dict], out_tokens: int = 400):
        self.n += 1
        content = [{"type": "text", "text": text}] + [
            {"type": "tool_use", "id": f"tu{self.n}{i}", "name": n, "input": inp} for i, (n, inp) in enumerate(tools)]
        self.recs.append({"type": "assistant", "sessionId": self.sid, "timestamp": self._tick(),
                          "message": {"id": f"msg_{self.sid}_{self.n}", "model": "claude-opus-5-5", "role": "assistant",
                                      "content": content,
                                      "usage": {"input_tokens": 50, "cache_read_input_tokens": 8000, "output_tokens": out_tokens}}})
        for i, (_, _) in enumerate(tools):
            self.recs.append({"type": "user", "sessionId": self.sid, "timestamp": self._tick(0.2),
                              "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"tu{self.n}{i}", "content": "ok"}]}})
        return self

    def interrupt(self):
        self.recs.append({"type": "user", "sessionId": self.sid, "timestamp": self._tick(),
                          "message": {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]}})
        return self

    def mode(self, m: str):
        self.recs.append({"type": "permission-mode", "sessionId": self.sid, "permissionMode": m})
        return self

    def cost(self, usd: float):
        self.recs.append({"type": "cost-state", "sessionId": self.sid, "totalCostUSD": usd})
        return self

    def write(self, project: str = "-work-demo-app"):
        d = OUT / project
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{self.sid}.jsonl").write_text("\n".join(json.dumps(r) for r in self.recs) + "\n")


EDIT = ("Edit", {"file_path": "/work/demo-app/src/cart.ts", "old_string": "a", "new_string": "b"})
TEST = ("Bash", {"command": "npm test"})
READ = ("Read", {"file_path": "/work/demo-app/src/cart.ts"})


def main():
    t0 = datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc)

    # 1. Good session: clear opener, plan mode, verification.
    (Builder("s01-good", t0).mode("plan")
     .human("The discount in src/cart.ts is applied twice when a coupon and a sale overlap. "
            "Fix it so the larger discount wins, keep the public API unchanged, and the tests in "
            "tests/cart.test.ts must pass.")
     .reminder().say("Plan: ...", READ, ("ExitPlanMode", {}))
     .human("Plan looks good, go ahead.").say("Done.", EDIT, TEST)
     .cost(0.84).write())

    # 2. Vague opener, corrections, no verification.
    (Builder("s02-vague", t0 + timedelta(days=1))
     .human("fix the cart").say("I changed the tax logic.", EDIT)
     .human("no, I meant the discount, not tax").say("Fixed discount.", EDIT)
     .human("na verdade é o cupom que está errado").say("Updated coupon.", EDIT)
     .interrupt().human("ok thanks").say("You're welcome.").cost(1.92).write())

    # 3. Abandoned session.
    Builder("s03-abandoned", t0 + timedelta(days=2)).human("hello?").say("Hi!").cost(0.03).write()

    # 4. Pasted a secret; slash command; subagent.
    (Builder("s04-secret", t0 + timedelta(days=3), cwd="/work/api")
     .human("<command-name>/init</command-name>").say("Created CLAUDE.md", ("Write", {"file_path": "/work/api/CLAUDE.md"}))
     .human("Use password=fakepass123 to call the endpoint in api/client.py and log the response")
     .say("Exploring", ("Agent", {"prompt": "explore"})).say("Done", EDIT, ("Bash", {"command": "pytest -q"}))
     .cost(0.55).write("-work-api"))

    # 5. Long session, browser verification.
    b = Builder("s05-long", t0 + timedelta(days=4)).human(
        "Build a settings page in app/settings.tsx with a dark-mode toggle that persists, then check it in the browser.")
    for i in range(22):
        b.say(f"step {i}", EDIT).human(f"next: tweak spacing on item {i}")
    b.say("Checked", ("mcp__Claude_Browser__computer", {"action": "screenshot"})).cost(4.10).write()

    # 6. Short but specific: 12 words, no follow-up needed. Length must not be punished.
    (Builder("s06-terse", t0 + timedelta(days=5))
     .human("Fix the failing test in tests/cart.test.ts; preserve the public API.")
     .say("Fixed; all tests pass. Want me to also add a regression test?", READ, EDIT, TEST)
     .human("yes please").say("Added.", EDIT, TEST).cost(0.40).write())

    # 7. Vague opener: the agent has to ask before acting.
    (Builder("s07-clarify", t0 + timedelta(days=6))
     .human("update the docs")
     .say("Which docs do you mean: the README or the API reference?")
     .human("README, the install section").say("Updated.", ("Edit", {"file_path": "/work/demo-app/README.md"}))
     .cost(0.12).write())
    print(f"Wrote fixtures to {OUT}")


if __name__ == "__main__":
    main()
