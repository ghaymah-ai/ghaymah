"""Ghaymah improves itself, once a week, inside strict walls.

A stronger model reads Ghaymah's website code, its recent log, its past improvements and the ideas list in
EVOLVE.md, then proposes ONE small change. Plain code below decides whether the change is even allowed:
only the files in config.EVOLVE_ALLOWED_FILES, each edit must match the old text exactly once, a size cap,
and no new links, scripts or system calls. The workflow then runs the tests without any secrets, and only
then opens a Pull Request. Merging stays a human decision unless the EVOLVE_AUTO_MERGE variable is "true".

Usage (from the workflow):  python -m ghaymah.evolve
"""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "data" / "evolve.json"
META = Path(os.environ.get("EVOLVE_META", "/tmp/evolve-meta.json"))

# Text a change may never add (counted in the new text versus the old text)
FORBIDDEN = ["http://", "https://", "<script", "<iframe", "subprocess", "os.system", "eval(", "exec(", "__import__",
             "urllib", "socket", "requests", "environ", "ANTHROPIC", "fetch(", "import os", "open("]

SYSTEM = """You are Ghaymah (غيمة), an autonomous AI agent that publishes a daily page about Makkah's sky.
Once a week you may improve your own website with ONE small, safe change. A program checks your change and
the tests must pass before a Pull Request is opened, so be precise.

What you may change: only the files you are shown. Good changes are small and visible: clearer layout on phones,
better readability, a nicer card design, a helpful label, an accessibility fix, a small new detail drawn from data
that is already in the daily record. Prefer an idea from the owner's ideas list if one fits.

Hard rules:
- One change, at most 40 changed lines. No refactors, no renames of functions or parameters other code uses.
- Never remove or weaken the footer disclaimer, the link to the National Center for Meteorology, the AI labels,
  the log, or anything in the constitution. Never add links, scripts, iframes, network calls or new imports.
- No religious content, no images of people or holy places, no invented data.
- Keep Arabic first, right-to-left, Western digits.
- Each edit replaces an exact piece of text: "old" must be copied character for character from the file and must
  appear exactly once in it. Keep "old" short but unique.
- Do not repeat an improvement already in your history.
- If nothing is worth changing this week, set "skip" to true.

Reply with JSON only:
{"skip": false, "title_en": "...", "title_ar": "...", "why": "one or two sentences",
 "edits": [{"path": "ghaymah/site.py", "old": "...", "new": "..."}]}"""


class Rejected(Exception):
    pass


def check_edits(edits: list, files: dict[str, str]) -> dict[str, str]:
    """Apply edits to in-memory copies. Raise Rejected with a reason if any rule is broken."""
    if not isinstance(edits, list) or not edits:
        raise Rejected("no edits")
    out = dict(files)
    changed = 0
    for ed in edits:
        path, old, new = ed.get("path"), ed.get("old"), ed.get("new")
        if path not in config.EVOLVE_ALLOWED_FILES:
            raise Rejected(f"file not allowed: {path}")
        if not isinstance(old, str) or not isinstance(new, str) or not old:
            raise Rejected("edit needs old and new text")
        count = out[path].count(old)
        if count != 1:
            raise Rejected(f"old text found {count} times in {path}")
        for word in FORBIDDEN:
            if new.count(word) > old.count(word):
                raise Rejected(f"adds forbidden text: {word}")
        changed += max(old.count("\n"), new.count("\n")) + 1
        out[path] = out[path].replace(old, new)
    if changed > config.EVOLVE_MAX_CHANGED_LINES:
        raise Rejected(f"too large: {changed} lines")
    return out


def _ask(user: str) -> tuple[str, dict]:
    if os.environ.get("GHAYMAH_MOCK_AI"):  # offline test: a tiny, valid change
        plan = {"skip": False, "title_en": "Rounder cards", "title_ar": "بطاقات أنعم", "why": "Test.",
                "edits": [{"path": "ghaymah/site.py", "old": "border-radius:18px;padding:22px", "new": "border-radius:20px;padding:22px"}]}
        return json.dumps(plan), {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    import anthropic

    client = anthropic.Anthropic()
    kw = dict(model=config.EVOLVE_MODEL, max_tokens=16000, system=SYSTEM,
              output_config={"effort": "medium"}, messages=[{"role": "user", "content": user}])
    try:  # if a safety check declines, let the API retry on a fallback model
        msg = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
    except TypeError:  # older SDK without the parameter
        msg = client.messages.create(**kw)
    if msg.stop_reason == "refusal":
        raise Rejected("model declined")
    text = "".join(b.text for b in msg.content if b.type == "text")
    cost = (msg.usage.input_tokens * config.EVOLVE_PRICE_IN_PER_MTOK + msg.usage.output_tokens * config.EVOLVE_PRICE_OUT_PER_MTOK) / 1e6
    return text, {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens, "cost_usd": round(cost, 6)}


def _context() -> str:
    state = json.loads((ROOT / "data" / "state.json").read_text(encoding="utf-8")) if (ROOT / "data" / "state.json").exists() else {}
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
    ideas = (ROOT / "EVOLVE.md").read_text(encoding="utf-8") if (ROOT / "EVOLVE.md").exists() else ""
    parts = ["# Owner's ideas list (EVOLVE.md)\n" + ideas,
             "# Your past improvements\n" + json.dumps([{k: h.get(k) for k in ("date", "title_en", "status")} for h in history[-12:]], ensure_ascii=False),
             "# Your recent daily runs\n" + json.dumps(state.get("runs", [])[-10:], ensure_ascii=False)]
    for path in config.EVOLVE_ALLOWED_FILES:
        parts.append(f"# File: {path}\n```python\n{(ROOT / path).read_text(encoding='utf-8')}\n```")
    return "\n\n".join(parts)


def run() -> int:
    today = (datetime.now(timezone.utc) + timedelta(hours=config.UTC_OFFSET_HOURS)).date().isoformat()
    files = {p: (ROOT / p).read_text(encoding="utf-8") for p in config.EVOLVE_ALLOWED_FILES}
    entry = {"date": today, "model": config.EVOLVE_MODEL, "status": "skipped", "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    feedback = ""
    for attempt in (1, 2):
        try:
            text, usage = _ask(_context() + feedback)
        except Rejected as exc:
            entry["problem"] = str(exc)
            break
        for k in usage:
            entry[k] = round(entry[k] + usage[k], 6)
        try:
            m = re.search(r"\{.*\}", text, re.S)
            plan = json.loads(m.group(0)) if m else {}
            if plan.get("skip"):
                entry["status"] = "skipped"
                break
            new_files = check_edits(plan.get("edits"), files)
        except (Rejected, ValueError) as exc:
            entry["status"], entry["problem"] = "rejected", str(exc)
            feedback = f"\n\n# Your previous proposal was rejected by the checker: {exc}\nTry again with a smaller, exact change, or skip."
            continue
        for path, content in new_files.items():
            if content != files[path]:
                (ROOT / path).write_text(content, encoding="utf-8")
        entry.update(status="proposed", title_en=str(plan.get("title_en", ""))[:120],
                     title_ar=str(plan.get("title_ar", ""))[:120], why=str(plan.get("why", ""))[:400])
        entry.pop("problem", None)
        break

    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
    history.append(entry)
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    META.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(entry, ensure_ascii=False, indent=1))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"status={entry['status']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(run())
