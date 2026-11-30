"""Model BERTopic final TK-3 (RQ-1, RQ-2) + pembanding LDA/NMF."""
import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
from sklearn.metrics.pairwise import cosine_similarity
CFG = dict(embedding="paraphrase-multilingual-MiniLM-L12-v2", min_cluster_size=8, n_neighbors=15, min_samples=8, seed=42)
df = pd.read_parquet("out/docs.parquet"); mask = df.employment_issue.eq(1).values
sub = df[mask].reset_index(drop=True)
docs = sub.text_topic.tolist(); tokens = [tokenize(t) for t in sub.text_clean]
Eall = np.load("out/emb_minilm.npy"); E = Eall[mask]
m = build(CFG["min_cluster_size"], CFG["n_neighbors"], CFG["min_samples"], CFG["seed"])
topics, _ = m.fit_transform(docs, E); topics = np.array(topics)
tw0 = topic_words(m)
pre = dict(n_topics=len(tw0), outlier_n=int((topics == -1).sum()), outlier_pct=round(100*np.mean(topics == -1), 1),
           c_v=round(coherence(list(tw0.values()), tokens), 4), c_npmi=round(coherence(list(tw0.values()), tokens, "c_npmi"), 4),
           diversity=round(diversity(list(tw0.values())), 3))
# similarity of outliers to nearest topic centroid
cent = np.vstack([E[topics == t].mean(0) for t in sorted(tw0)])
sim = cosine_similarity(E, cent)
out_idx = np.where(topics == -1)[0]
print("outlier max-sim quantiles:", np.round(np.quantile(sim[out_idx].max(1), [.1,.25,.5,.75,.9]), 3))
TH = 0.5
new = topics.copy()
best = sim.argmax(1); bestsim = sim.max(1); tids = np.array(sorted(tw0))
for i in out_idx:
    if bestsim[i] >= TH: new[i] = tids[best[i]]
m.update_topics(docs, topics=new.tolist(), vectorizer_model=vectorizer())
tw = topic_words(m)
post = dict(outlier_n=int((new == -1).sum()), outlier_pct=round(100*np.mean(new == -1), 1),
            c_v=round(coherence(list(tw.values()), tokens), 4), c_npmi=round(coherence(list(tw.values()), tokens, "c_npmi"), 4),
            diversity=round(diversity(list(tw.values())), 3), threshold=TH)
print("pre", pre); print("post", post)
sub["topic"] = new; sub["topic_before_outlier_reduction"] = topics
# representative docs: 5 nearest to centroid among original members
rep = {}
for t in sorted(tw):
    idx = np.where(topics == t)[0]
    c = E[idx].mean(0, keepdims=True); s = cosine_similarity(E[idx], c).ravel()
    rep[t] = [sub.text_topic[i] for i in idx[np.argsort(-s)[:5]]]
info = []
N = len(sub)
for t in sorted(set(new)):
    g = sub[sub.topic == t]
    info.append(dict(topic=t, n=len(g), share_pct=round(100*len(g)/N, 1),
        top_words=", ".join(tw.get(t, [])) if t != -1 else "(outlier)",
        abroad_aspiration_n=int(g.abroad_aspiration.sum()), abroad_aspiration_pct=round(100*g.abroad_aspiration.mean(), 1),
        abroad_discourse_n=int(g.abroad_discourse.sum()), abroad_discourse_pct=round(100*g.abroad_discourse.mean(), 1),
        any_abroad_pct=round(100*((g.abroad_aspiration + g.abroad_discourse) > 0).mean(), 1),
        issue_abroad_link_n=int(g.issue_abroad_link.sum()),
        median_likes=float(pd.to_numeric(g.like_count, errors="coerce").median()),
        median_views=float(pd.to_numeric(g.view_count, errors="coerce").median()),
        rep_docs=" || ".join(rep.get(t, []))))
info = pd.DataFrame(info); info.to_csv("out/topic_info.csv", index=False)
sub[["post_id", "month", "topic", "topic_before_outlier_reduction", "abroad_aspiration", "abroad_discourse", "issue_abroad_link"]].to_csv("out/doc_topics.csv", index=False)
pd.crosstab(sub.topic, sub.month).to_csv("out/topic_by_month.csv")
# RQ-2 secondary: abroad posts outside the 985 mapped to nearest topic (similarity >= TH)
ab = df[(~mask) & ((df.abroad_aspiration == 1) | (df.abroad_discourse == 1))].copy()
cent2 = np.vstack([E[new == t].mean(0) for t in sorted(tw)])
s2 = cosine_similarity(Eall[ab.index.values], cent2)
ab["nearest_topic"] = np.where(s2.max(1) >= TH, np.array(sorted(tw))[s2.argmax(1)], -1)
ab["nearest_sim"] = s2.max(1).round(3)
ab[["post_id", "month", "abroad_aspiration", "abroad_discourse", "nearest_topic", "nearest_sim"]].to_csv("out/abroad_only_mapping.csv", index=False)
print("abroad-only posts:", len(ab), "mapped:", int((ab.nearest_topic != -1).sum()))
print(ab.nearest_topic.value_counts().head(10).to_dict())
# Baselines LDA & NMF with same k, same tokens
from gensim.models import LdaModel
from gensim.corpora import Dictionary
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
k = len(tw); d = Dictionary(tokens); d.filter_extremes(no_below=2, no_above=0.5)
bow = [d.doc2bow(t) for t in tokens]
base = []
for seed in [42, 7, 123]:
    lda = LdaModel(bow, num_topics=k, id2word=d, random_state=seed, passes=20, alpha="auto")
    lt = [[w for w, _ in lda.show_topic(i, 10)] for i in range(k)]
    base.append(dict(model="LDA", seed=seed, k=k, c_v=coherence(lt, tokens), c_npmi=coherence(lt, tokens, "c_npmi"), diversity=diversity(lt)))
    tf = TfidfVectorizer(tokenizer=lambda x: x, preprocessor=lambda x: x, token_pattern=None, min_df=2, max_df=0.5)
    X = tf.fit_transform(tokens); nmf = NMF(n_components=k, random_state=seed, init="nndsvda", max_iter=500).fit(X)
    vocab = np.array(tf.get_feature_names_out())
    nt = [list(vocab[np.argsort(-c)[:10]]) for c in nmf.components_]
    base.append(dict(model="NMF", seed=seed, k=k, c_v=coherence(nt, tokens), c_npmi=coherence(nt, tokens, "c_npmi"), diversity=diversity(nt)))
    if seed == 42:
        pd.DataFrame({"LDA": [", ".join(x) for x in lt], "NMF": [", ".join(x) for x in nt]}).to_csv("out/baseline_topics_seed42.csv", index=False)
b = pd.DataFrame(base); b.to_csv("out/baseline_runs.csv", index=False)
print(b.groupby("model")[["c_v", "c_npmi", "diversity"]].agg(["mean", "std"]).round(3))
json.dump(dict(config=CFG, before_outlier_reduction=pre, after_outlier_reduction=post), open("out/final_model_summary.json", "w"), indent=2)
m.save("out/bertopic_final", serialization="safetensors", save_ctfidf=True, save_embedding_model=CFG["embedding"])
