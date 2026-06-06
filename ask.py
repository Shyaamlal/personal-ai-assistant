"""
ask.py — answer a question from your notes (a small context-engineering demo).

The model never sees your whole vault. We:
  1. split the notes into chunks,
  2. retrieve only the chunks relevant to the question (keyword overlap),
  3. build a prompt that tells the model to answer only from that context.

Selecting what the model sees keeps answers grounded and the request small. It
is also where privacy lives: you never retrieve what shouldn't be sent.

Usage:  python ask.py "what did I say about irrigation?"
"""

import os
import re
import sys
import glob

from llm import chat

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES_DIR = os.path.join(HERE, "sample_notes")
TOP_K = 4  # how many chunks to put in front of the model


def load_chunks() -> list[str]:
    """Read every note file and split into paragraph-sized chunks."""
    chunks = []
    for path in glob.glob(os.path.join(NOTES_DIR, "*.md")):
        with open(path, encoding="utf-8") as f:
            # Blank line = chunk boundary. Simple, predictable, good enough.
            for block in re.split(r"\n\s*\n", f.read()):
                block = block.strip()
                if block:
                    chunks.append(block)
    return chunks


def retrieve(question: str, chunks: list[str], k: int = TOP_K) -> list[str]:
    """Rank chunks by keyword overlap with the question; return the top k.

    Deterministic and transparent — you can see exactly why a chunk was chosen.
    A production system would swap this for embeddings, but the principle (send
    only the relevant slice, not everything) is the same.
    """
    q_words = set(re.findall(r"\w+", question.lower()))

    def score(chunk: str) -> int:
        c_words = set(re.findall(r"\w+", chunk.lower()))
        return len(q_words & c_words)

    ranked = sorted(chunks, key=score, reverse=True)
    return [c for c in ranked if score(c) > 0][:k]


SYSTEM = (
    "You are a careful assistant answering only from the user's notes. "
    "Use ONLY the context provided. If the answer isn't in it, say so plainly. "
    "Do not invent details. Be concise."
)


def answer(question: str) -> str:
    context = retrieve(question, load_chunks())
    if not context:
        return "Nothing in your notes matches that."
    prompt = "Context from my notes:\n\n" + "\n\n---\n\n".join(context) + \
             f"\n\nQuestion: {question}"
    return chat(SYSTEM, prompt)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python ask.py "your question"')
    print(answer(" ".join(sys.argv[1:])))
