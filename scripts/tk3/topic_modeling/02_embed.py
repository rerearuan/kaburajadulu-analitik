import sys, numpy as np, pandas as pd
from sentence_transformers import SentenceTransformer
df = pd.read_parquet("out/docs.parquet")
for name, mid, prefix in [("minilm", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", ""),
                          ("e5base", "intfloat/multilingual-e5-base", "query: ")]:
    m = SentenceTransformer(mid, device="cpu")
    E = m.encode([prefix + t for t in df.text_topic.tolist()], batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    np.save(f"out/emb_{name}.npy", E); print(name, E.shape, flush=True)
