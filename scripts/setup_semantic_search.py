"""Download/cache the same BGE ONNX model family used by the supplied catalogue vectors."""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastembed import TextEmbedding

MODEL = os.environ.get("HACKERTUBE_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
CACHE = Path(os.environ.get("HACKERTUBE_MODEL_CACHE", Path.home() / ".cache" / "hackertube" / "fastembed"))
MARKER = CACHE / "hackertube-semantic-ready.json"

if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    print(f"Preparing CPU/ONNX query model: {MODEL}")
    encoder = TextEmbedding(model_name=MODEL, cache_dir=str(CACHE))
    import numpy as np
    vector = np.asarray(next(encoder.embed(["HackerTube local semantic search"])), dtype=np.float32)
    if vector.shape != (384,):
        raise SystemExit(f"Model dimension {vector.shape} does not match the supplied 384-dimensional catalogue vectors.")
    vector /= max(float(np.linalg.norm(vector)), 1e-12)
    files = [str(path.relative_to(CACHE)) for path in CACHE.rglob("*") if path.is_file() and path != MARKER]
    MARKER.write_text(json.dumps({"model": MODEL, "dimension": 384, "files": files}, indent=2), encoding="utf-8")
    print(f"Ready. Cached {len(files)} model files in {CACHE}")
