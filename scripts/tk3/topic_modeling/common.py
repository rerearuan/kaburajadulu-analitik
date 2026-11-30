"""Fungsi bersama untuk topic modeling TK-3."""
import re
import numpy as np, pandas as pd
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
from umap import UMAP
from hdbscan import HDBSCAN
from bertopic import BERTopic
from bertopic.representation import MaximalMarginalRelevance
from gensim.corpora import Dictionary
from gensim.models.coherencemodel import CoherenceModel

INFORMAL = """aja aku ak gue gw gua lu lo loe elo kamu km kau dia mereka kita kami kalian nya sih deh dong kok kan tuh tu
nih lah kah pun loh lho ya yaa yah iya ga gak nggak ngga enggak tidak tdk bukan belum udah udh sudah dah lagi lg masih
juga jg banget bgt bener emang emg memang kayak kyk kaya kek gitu gini gimana bagaimana kenapa knp mana apa siapa
kapan dgn dengan yg yang dan atau di ke dari pada untuk utk buat bwt sama sm karena karna krn jadi jd tapi tp terus trus
bisa bs mau mo pengen pgn ingin harus hrs ada adalah ini itu tsb aja sangat amat lebih paling cuma cuman hanya doang
orang org pas waktu kalo kalau klo kl biar agar supaya sampe sampai abis habis baru bikin dibikin punya gak2 wkwk wkwkwk
haha hahaha anjir anjay btw amp rt via https http co www com""".split()
# kata kueri pencarian: muncul di hampir semua dokumen karena cara data dikumpulkan
QUERY_TERMS = "cari mencari nyari susah sulit kerja kerjaan pekerjaan bekerja dapet dapat".split()
STOP = sorted(set(StopWordRemoverFactory().get_stop_words()) | set(INFORMAL) | set(ENGLISH_STOP_WORDS) | set(QUERY_TERMS))
TOKEN = re.compile(r"(?u)\b[a-z][a-z0-9]{2,}\b")

def tokenize(text):
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]

def vectorizer():
    return CountVectorizer(stop_words=STOP, token_pattern=r"(?u)\b[a-z][a-z0-9]{2,}\b",
                           ngram_range=(1, 2), min_df=2)

def build(min_cluster_size, n_neighbors, min_samples=None, seed=42, mmr=False):
    umap = UMAP(n_neighbors=n_neighbors, n_components=5, min_dist=0.0, metric="cosine", random_state=seed)
    hdb = HDBSCAN(min_cluster_size=min_cluster_size, min_samples=min_samples, metric="euclidean",
                  cluster_selection_method="eom", prediction_data=True)
    return BERTopic(umap_model=umap, hdbscan_model=hdb, vectorizer_model=vectorizer(),
                    top_n_words=10, calculate_probabilities=False, verbose=False,
                    representation_model=MaximalMarginalRelevance(diversity=0.3) if mmr else None)

def topic_words(model, n=10):
    out = {}
    for t in model.get_topics():
        if t == -1: continue
        out[t] = [w for w, _ in model.get_topic(t)][:n]
    return out

def coherence(word_lists, tokens, measure="c_v"):
    d = Dictionary(tokens)
    # hanya kata yang ada di kamus (bigram dipecah jadi unigram pertama yg dikenal)
    tl = []
    for ws in word_lists:
        uni = []
        for w in ws:
            for p in w.split():
                if p in d.token2id and p not in uni: uni.append(p)
        tl.append(uni[:10])
    tl = [t for t in tl if len(t) >= 3]
    if not tl: return float("nan")
    return CoherenceModel(topics=tl, texts=tokens, dictionary=d, coherence=measure, topn=10).get_coherence()

def diversity(word_lists):
    allw = [w for ws in word_lists for w in ws]
    return len(set(allw)) / len(allw) if allw else float("nan")
