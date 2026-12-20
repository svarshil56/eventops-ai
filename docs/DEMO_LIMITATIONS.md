# Demo Limitations

- **Simulated data:** `data/demo/` contains synthetic event counts and rules — **not** real event policies or live Neon data.
- **Deterministic providers:** `DeterministicDemoEmbedder` uses token hashing (not neural semantic embeddings); `DeterministicDemoLLMProvider` extracts the highest-overlap evidence chunk (not a generative LLM).
- **No persistence across restarts:** Demo alerts and vectors live in memory and reset via `python -m app.demo.reset`.
- **No benchmark validity:** Never report demo behavior as real retrieval/generation evaluation metrics.
