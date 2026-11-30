"""Tahap 1: siapkan teks untuk topic modeling dari corpus.csv tk2_v1."""
import sys, json, pandas as pd
from pathlib import Path
REPO = Path(sys.argv[2]); sys.path.insert(0, str(REPO))
from src.preprocess_text import prepare_topic_text, clean_text
slang = json.loads((REPO / "config/slang_dictionary.json").read_text())
df = pd.read_csv(sys.argv[1], dtype={"post_id": str}, encoding="utf-8-sig")
df["text_topic"] = df["text_raw"].map(lambda t: prepare_topic_text(t, slang))
df["text_clean"] = df["text_raw"].map(lambda t: clean_text(t, slang))
for c in ["employment_issue", "abroad_aspiration", "abroad_discourse", "issue_abroad_link"]:
    df[c] = df[c].astype(int)
df["month"] = df["timestamp_wib"].str[:7]
keep = ["post_id", "month", "timestamp_wib", "query_groups", "text_topic", "text_clean",
        "employment_issue", "abroad_aspiration", "abroad_discourse", "issue_abroad_link",
        "like_count", "retweet_count", "reply_count", "quote_count", "view_count", "selection_source"]
df[keep].to_parquet(sys.argv[3], index=False)
print(len(df), "rows; employment_issue=1:", df.employment_issue.sum(),
      "; empty text_topic:", (df.text_topic.str.len() == 0).sum(),
      "; median words:", df.text_topic.str.split().str.len().median())
