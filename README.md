# Personal AI Pipeline

A small, runnable reference for a private personal-AI pipeline: capture a
thought, ask questions over your own notes, and get a short daily reflection.
The model is the only part that's rented — capture, storage, and the choice of
what context gets sent all run on infrastructure you control.

It's a worked example to read and run, not a product — kept small and readable
on purpose.

## Files

| File | Does |
|------|------|
| `webhook.py` | Authenticated capture endpoint — POST a thought, it's appended to `captures.jsonl`. Stdlib only. |
| `ask.py` | Answers a question from your notes — retrieves the relevant chunks, then asks the model. |
| `witness.py` | Quotes your own words back to you — verbatim, no interpretation. |
| `llm.py` | One client for an OpenAI-compatible model (Groq, OpenAI, …). |
| `sample_notes/` | Synthetic notes, so it runs with no real personal data. |

## Run it (~5 minutes)

```bash
pip install -r requirements.txt
cp .env.example .env          # then fill in CAPTURE_TOKEN and your LLM key

# Ask a question over the sample notes
python ask.py "what did I say about irrigation?"

# Get a reflection
python witness.py

# Run the capture endpoint, then drop a thought into it
python webhook.py
curl -X POST http://127.0.0.1:8088/capture \
     -H "Authorization: Bearer <your CAPTURE_TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"text":"price a drip-irrigation starter kit"}'
```

## Design notes

- **Network.** `webhook.py` binds to `127.0.0.1`, not the public internet. The
  intended setup is an HTTPS reverse proxy (e.g. Caddy) as the only public-facing
  service, forwarding to the webhook over loopback. Auth uses a constant-time
  token compare.

- **Context selection.** `ask.py` does not send all your notes to the model. It
  splits them into chunks, keeps only the chunks relevant to the question, and
  builds a prompt that tells the model to answer only from that context. This
  keeps answers grounded in your notes and keeps each request small.

- **What leaves the machine.** Only the retrieved chunks reach the model. The
  capture log stays local and is gitignored. Sensitive notes are kept out by not
  retrieving them, rather than relying on the model to ignore them.

- **The reflection is a mirror.** `witness.py` only quotes your own words back —
  an open intention, or something written more than once. It does not interpret,
  advise, or infer meaning. That constraint is what makes it safe to run
  unattended.

## Not included

This is a reference, not a deployment. A real setup would add HTTPS in front
(Caddy and a domain), the webhook running as a non-root service that restarts on
boot, a scheduler for `witness.py`, and embeddings in place of keyword retrieval
once the notes outgrow it.

## License

MIT.
