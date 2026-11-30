import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
from sklearn.cluster import KMeans
df = pd.read_parquet("out/docs.parquet")
mask = ((df.abroad_aspiration == 1) | (df.abroad_discourse == 1)).values
sub = df[mask].reset_index(drop=True); docs = sub.text_topic.tolist()
tokens = [tokenize(t) for t in sub.text_clean]; E = np.load("out/emb_minilm.npy")[mask]
print("asp subset of disc?", int(((sub.abroad_aspiration==1)&(sub.abroad_discourse==0)).sum()))
def bk(k, seed):
    return BERTopic(umap_model=UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine", random_state=seed),
                    hdbscan_model=KMeans(n_clusters=k, random_state=seed, n_init=10), vectorizer_model=vectorizer(), top_n_words=10)
res = []
for k in range(4, 13):
    for seed in [42, 7, 123]:
        m = bk(k, seed); t, _ = m.fit_transform(docs, E); tw = topic_words(m)
        res.append(dict(k=k, seed=seed, c_v=coherence(list(tw.values()), tokens), npmi=coherence(list(tw.values()), tokens, "c_npmi"), div=diversity(list(tw.values()))))
r = pd.DataFrame(res); r.to_csv("out/abroad_kmeans_grid.csv", index=False)
print(r.groupby("k")[["c_v", "npmi", "div"]].agg(["mean", "std"]).round(3))
for _ in [0]:
    for mcs, nn, ms in [(5, 5, 3), (6, 8, 3)]:
        m = build(mcs, nn, ms, 42); t, _ = m.fit_transform(docs, E); tw = topic_words(m)
        print("hdbscan", mcs, nn, ms, len(tw), round(np.mean(np.array(t) == -1)*100, 1), round(coherence(list(tw.values()), tokens), 3))
