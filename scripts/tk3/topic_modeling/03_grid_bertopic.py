import itertools, json, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
from common import *
df = pd.read_parquet("out/docs.parquet")
mask = df.employment_issue.eq(1).values
docs = df.text_topic[mask].tolist()
tokens = [tokenize(t) for t in df.text_clean[mask]]
rows = []
for emb, mcs, nn, ms in itertools.product(["minilm", "e5base"], [8, 10, 15, 20], [10, 15], [None, 3]):
    E = np.load(f"out/emb_{emb}.npy")[mask]
    m = build(mcs, nn, ms)
    topics, _ = m.fit_transform(docs, E)
    tw = topic_words(m)
    k = len(tw); out = float(np.mean(np.array(topics) == -1))
    r = dict(embedding=emb, min_cluster_size=mcs, n_neighbors=nn, min_samples=ms if ms else mcs,
             n_topics=k, outlier_pct=round(100*out, 1),
             c_v=round(coherence(list(tw.values()), tokens, "c_v"), 4),
             c_npmi=round(coherence(list(tw.values()), tokens, "c_npmi"), 4),
             diversity=round(diversity(list(tw.values())), 3))
    rows.append(r); print(r, flush=True)
pd.DataFrame(rows).to_csv("out/grid_bertopic.csv", index=False)
