# Topic modeling TK-3 (RQ-1 dan RQ-2)

## Isi folder
- skrip berurutan `01_prep.py` sampai `08_figures.py`
- `common.py` (stopword, pembangun model, coherence), `labels.py` (label topik), `requirements.txt`
- semua keluaran (tabel CSV/JSON, gambar, embedding) ditulis ke `out/`, yang **tidak** di-commit

## Cara menjalankan ulang (Python 3.11+)
```
pip install -r requirements.txt
mkdir -p out   # keluaran ditulis ke out/
python 01_prep.py <path/corpus.csv tk2_v1> <path/root repo ini> out/docs.parquet
python 02_embed.py          # unduh model dari Hugging Face, ~3 menit di CPU
python 03_grid_bertopic.py  # 32 konfigurasi
python 04_stability.py      # 5 seed untuk 3 kandidat
python 05_final_model.py    # model final + reduksi outlier + baseline LDA/NMF
python 06_abroad_grid.py    # pilih k untuk 447 unggahan luar negeri
python 07_abroad_model.py
python 08_figures.py
```
`01_prep.py` memakai `prepare_topic_text` dan `clean_text` dari `src/preprocess_text.py` di repo, jadi teksnya sama dengan pipeline TK-2.

## Keputusan utama
| Hal | Pilihan | Alasan |
| --- | --- | --- |
| Dokumen RQ-1 | 985 unggahan `employment_issue = 1` | sesuai laporan TK-2 |
| Teks | `text_topic` (tanpa URL/mention, tanpa stemming) | embedding transformer butuh kalimat utuh |
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` | c_v sebanding dengan `multilingual-e5-base`, tetapi outlier jauh lebih sedikit (grid 32 konfigurasi) |
| UMAP | n_neighbors 15, n_components 5, min_dist 0, cosine, seed 42 | |
| HDBSCAN | min_cluster_size 8, min_samples 8 | c_v tertinggi dan paling stabil di 5 seed (0,453 ± 0,011) |
| Representasi | c-TF-IDF, unigram+bigram, min_df 2, stopword Sastrawi + informal + kata kueri | kata kueri ("cari", "susah", "kerja") ada di hampir semua dokumen karena cara pengumpulan |
| Outlier | dipetakan ke centroid topik terdekat bila cosine ≥ 0,5 | 29,6% → 5,0% |
| RQ-2 | BERTopic + KMeans (k = 7) pada 447 unggahan luar negeri | HDBSCAN hanya menghasilkan 2 klaster; c_v mendatar mulai k = 7 dan paling stabil |

## Berkas penting untuk anggota lain
- `out/doc_topics.csv`: topik setiap unggahan (post_id → topic). **Rere memakai ini untuk sentimen per topik (RQ-3).**
- `out/topic_info_labeled.csv`: ukuran, kata kunci, draf label, tema, persentase luar negeri, 5 contoh unggahan per topik.
- `out/abroad_doc_topics.csv`: topik luar negeri (A0–A6) dan topik keresahan terdekat untuk tiap unggahan luar negeri.

## Privasi
`topic_info_labeled.csv` dan `abroad_topic_info_labeled.csv` memuat teks asli (tanpa mention). Jangan unggah keduanya, `docs.parquet`, atau file embedding ke repo publik. Kutipan di laporan harus parafrasa.
