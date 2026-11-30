import numpy as np, pandas as pd, warnings, json; warnings.filterwarnings("ignore")
from common import *
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
df = pd.read_parquet("out/docs.parquet")
mask = ((df.abroad_aspiration == 1) | (df.abroad_discourse == 1)).values
sub = df[mask].reset_index(drop=True); docs = sub.text_topic.tolist()
tokens = [tokenize(t) for t in sub.text_clean]; E = np.load("out/emb_minilm.npy")[mask]
K = 7
m = BERTopic(umap_model=UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine", random_state=42),
             hdbscan_model=KMeans(n_clusters=K, random_state=42, n_init=10), vectorizer_model=vectorizer(), top_n_words=10)
t, _ = m.fit_transform(docs, E); t = np.array(t); tw = topic_words(m); sub["abroad_topic"] = t
# grievance topic of each abroad post: own topic if in 985 else nearest grievance centroid (sim >= 0.5)
dt = pd.read_csv("out/doc_topics.csv", dtype={"post_id": str}); amap = pd.read_csv("out/abroad_only_mapping.csv", dtype={"post_id": str})
g = dict(zip(dt.post_id, dt.topic)); g.update(dict(zip(amap.post_id, amap.nearest_topic)))
sub["grievance_topic"] = sub.post_id.map(g)
rows = []
for k in range(K):
    idx = np.where(t == k)[0]; c = E[idx].mean(0, keepdims=True); s = cosine_similarity(E[idx], c).ravel()
    gg = sub.loc[idx]
    rows.append(dict(abroad_topic=k, n=len(idx), share_pct=round(100*len(idx)/len(sub), 1),
        personal_aspiration_pct=round(100*gg.abroad_aspiration.mean(), 1),
        employment_issue_pct=round(100*gg.employment_issue.mean(), 1),
        top_words=", ".join(tw[k]), top_grievance_topics=str(gg.grievance_topic.value_counts().head(3).to_dict()),
        rep_docs=" || ".join(gg.text_topic.values[np.argsort(-s)[:6]])))
info = pd.DataFrame(rows); info.to_csv("out/abroad_topic_info.csv", index=False)
sub[["post_id", "month", "abroad_aspiration", "abroad_discourse", "employment_issue", "abroad_topic", "grievance_topic"]].to_csv("out/abroad_doc_topics.csv", index=False)
pd.crosstab(sub.abroad_topic, sub.grievance_topic).to_csv("out/abroad_x_grievance.csv")
json.dump(dict(n_docs=len(sub), k=K, clustering="KMeans", c_v=coherence(list(tw.values()), tokens), c_npmi=coherence(list(tw.values()), tokens, "c_npmi"), diversity=diversity(list(tw.values()))), open("out/abroad_model_summary.json", "w"), indent=2)
for _, r in info.iterrows():
    print(f"\n## A{r.abroad_topic} n={r.n} ({r.share_pct}%) asp={r.personal_aspiration_pct}% emp={r.employment_issue_pct}% | {r.top_words} | griev {r.top_grievance_topics}")
    for x in r.rep_docs.split(" || "): print("  -", x[:200])
