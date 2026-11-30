import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
df = pd.read_parquet("out/docs.parquet"); mask = df.employment_issue.eq(1).values
docs = df.text_topic[mask].tolist(); tokens = [tokenize(t) for t in df.text_clean[mask]]
E = np.load("out/emb_minilm.npy")[mask]
rows=[]
for name,(mcs,nn,ms) in {"A":(15,10,3),"B":(8,15,8),"C":(20,15,3)}.items():
    for seed in [42,7,123,2026,99]:
        m=build(mcs,nn,ms,seed); t,_=m.fit_transform(docs,E); tw=topic_words(m)
        rows.append(dict(cand=name,seed=seed,k=len(tw),out=round(100*np.mean(np.array(t)==-1),1),
            c_v=round(coherence(list(tw.values()),tokens),3),npmi=round(coherence(list(tw.values()),tokens,"c_npmi"),3),div=round(diversity(list(tw.values())),3)))
r=pd.DataFrame(rows); r.to_csv("out/stability_candidates.csv",index=False)
print(r.groupby("cand")[["k","out","c_v","npmi","div"]].agg(["mean","std"]).round(3))
m=build(8,15,8,42); t,_=m.fit_transform(docs,E)
for k,v in m.get_topic_info().iterrows(): print(v.Topic, v.Count, " ".join(v.Representation[:10]))
