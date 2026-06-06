"""
witness.py — quote the user's own words back to them.

Surfaces 1-2 things already written (an open intention, or something noted more
than once) and quotes them verbatim. It does not analyse, advise, or infer
meaning — it only mirrors. That keeps it safe to run unattended.

In a real deployment this would be scheduled (cron) and the line delivered to a
chat app. Here it prints, so the selection is easy to inspect.

Usage:  python witness.py
"""

import os
import glob

from llm import chat

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES_DIR = os.path.join(HERE, "sample_notes")


def load_notes() -> str:
    parts = []
    for path in glob.glob(os.path.join(NOTES_DIR, "*.md")):
        with open(path, encoding="utf-8") as f:
            parts.append(f.read())
    return "\n\n".join(parts)


# The whole safety of the witness lives in this instruction.
SYSTEM = (
    "You surface the person's own words back to them — nothing more.\n"
    "From the notes, pick 1-2 items that read as an open intention or that "
    "appear more than once.\n"
    "Rules:\n"
    "- Quote their exact words. Do not paraphrase.\n"
    "- Do NOT interpret, analyse, advise, or guess at meaning or feelings.\n"
    "- Frame each as a gentle reminder, e.g. \"You wrote: ...\".\n"
    "- If nothing clearly qualifies, say only: \"Nothing to surface today.\"\n"
    "Keep it short and warm."
)


def witness() -> str:
    notes = load_notes().strip()
    if not notes:
        return "Nothing to surface today."
    return chat(SYSTEM, f"My notes:\n\n{notes}")


if __name__ == "__main__":
    print(witness())
