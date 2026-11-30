#!/usr/bin/env python3
"""
predict_sentiment_gemini.py
Klasifikasi sentimen wacana ketenagakerjaan dan #KaburAjaDulu menggunakan Gemini API.
Menghasilkan prediksi.csv dengan kolom: post_id, sentimen_pred.
Mendukung checkpointing/resume otomatis dan retry handling.
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import urllib.error
import pandas as pd

SYSTEM_PROMPT = """Anda adalah pakar anotasi sentimen media sosial berbahasa Indonesia untuk penelitian keresahan ketenagakerjaan dan fenomena #KaburAjaDulu di platform X (Twitter).
Tugas Anda adalah mengklasifikasikan setiap unggahan ke salah satu dari 3 kategori: "negatif", "positif", atau "netral".

Pedoman Penilaian:
1. "negatif":
   - Keluhan, kekecewaan, keputusasaan, kemarahan, kecemasan, pesimisme, atau kelelahan mental seputar mencari kerja, pengangguran, gaji rendah/UMR tidak layak, PHK, syarat kerja diskriminatif/tidak masuk akal, atau lingkungan kerja eksploitatif.
   - SARKASME / SINISME HARUS DINILAI NEGATIF (contoh: "gaji UMR disuruh kerja 12 jam, mantap betul emang" -> negatif).
   - Keinginan kabur/pindah ke luar negeri yang didorong oleh rasa kecewa, putus asa, atau muak dengan kondisi di dalam negeri (contoh: "di sini gak dihargai, mending kabur aja ke jepang" -> negatif).

2. "positif":
   - Rasa syukur, harapan, optimisme, doa, semangat, kabar gembira, atau ucapan selamat atas pencapaian karier (contoh: "alhamdulillah setelah setahun akhirnya lolos interview", "semangat pejuang rupiah").
   - Niat bekerja ke luar negeri yang disampaikan dengan antusiasme, harapan masa depan yang cerah, atau rasa syukur (contoh: "bismillah persiapan visa tokutei ginou, semoga lancar" -> positif).

3. "netral":
   - Berita objektif atau laporan statistik yang disampaikan tanpa opini/komentar emosional pribadi penulis (contoh: "BPS laporkan pengangguran turun 0.5%").
   - Pertanyaan informatif tanpa nada mengeluh (contoh: "ada yang tahu info kerja di australia bidang hospitality?").
   - Pembahasan umum atau tips karier yang murni bersifat informasional.

Kembalikan HANYA format JSON valid berupa list of objects:
[
  {"post_id": "...", "sentimen": "negatif"|"positif"|"netral"}
]"""

def get_api_key(explicit_key=None):
    if explicit_key:
        return explicit_key
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ.get("GEMINI_API_KEY")
    
    # Try reading from .env in current or parent dirs
    candidate_paths = [
        ".env",
        "/Users/reginaaruan/Downloads/TK3_Kelompok/Rere/.env",
        "/Users/reginaaruan/Documents/ANMEDSOS/.env"
    ]
    for p in candidate_paths:
        if os.path.exists(p):
            with open(p) as f:
                for line in f:
                    if line.strip().startswith("GEMINI_API_KEY="):
                        return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    raise ValueError("GEMINI_API_KEY tidak ditemukan! Sediakan via .env atau argumen --api-key.")

def call_gemini_batch(batch_items, api_key, model_name="gemini-3.1-flash-lite", max_retries=5):
    """
    Kirim satu batch tweet ke Gemini API via REST generateContent.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    
    # Format input as a JSON array string for the model to analyze
    batch_input_str = json.dumps(batch_items, ensure_ascii=False)
    
    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": [{
            "parts": [{
                "text": f"Klasifikasikan sentimen untuk setiap unggahan berikut:\n{batch_input_str}"
            }]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.1
        }
    }
    
    data_bytes = json.dumps(payload).encode("utf-8")
    
    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(
                url,
                data=data_bytes,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                res_json = json.loads(resp.read().decode("utf-8"))
                output_text = res_json["candidates"][0]["content"]["parts"][0]["text"]
                results = json.loads(output_text)
                return results
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            if e.code in [429, 503]:
                wait_time = 3 * attempt
                print(f"  [HTTP {e.code}] Rate limit/overload. Menunggu {wait_time}s lalu retry (percobaan {attempt}/{max_retries})...")
                time.sleep(wait_time)
            else:
                print(f"  [HTTP Error {e.code}]: {err_body[:200]}")
                if attempt == max_retries:
                    raise
                time.sleep(2)
        except Exception as e:
            print(f"  [Error]: {e}. Menunggu 2s lalu retry...")
            time.sleep(2)
            if attempt == max_retries:
                raise

    raise RuntimeError(f"Gagal memproses batch setelah {max_retries} percobaan.")

def main():
    parser = argparse.ArgumentParser(description="Klasifikasi Sentimen dengan Gemini API")
    parser.add_argument("--input", default="/Users/reginaaruan/Downloads/TK3_Kelompok/Rere/corpus.csv", help="Path corpus.csv")
    parser.add_argument("--prep", default="/Users/reginaaruan/Documents/ANMEDSOS/data/releases/tk2_v1/preprocessed.csv", help="Path preprocessed.csv")
    parser.add_argument("--output", default="/Users/reginaaruan/Downloads/TK3_Kelompok/Rere/prediksi.csv", help="Path output prediksi.csv")
    parser.add_argument("--checkpoint", default="/Users/reginaaruan/Downloads/TK3_Kelompok/Rere/prediksi_checkpoint.json", help="Path checkpoint")
    parser.add_argument("--batch-size", type=int, default=25, help="Ukuran batch tweet per request")
    parser.add_argument("--model", default="gemini-3.1-flash-lite", help="Nama model Gemini")
    parser.add_argument("--api-key", default=None, help="API key")
    args = parser.parse_args()

    api_key = get_api_key(args.api_key)
    print(f"Menggunakan model: {args.model}")

    # Load dataset
    if os.path.exists(args.prep):
        print(f"Membaca data dari: {args.prep}")
        df = pd.read_csv(args.prep, dtype={"post_id": str})
        text_col = "text_sentiment" if "text_sentiment" in df.columns else "text_clean"
    else:
        print(f"Membaca data dari: {args.input}")
        df = pd.read_csv(args.input, dtype={"post_id": str})
        text_col = "text_raw"

    print(f"Total unggahan yang akan diklasifikasikan: {len(df)}")

    # Load existing checkpoint if available
    predictions = {}
    if os.path.exists(args.checkpoint):
        try:
            with open(args.checkpoint, "r") as f:
                predictions = json.load(f)
            print(f"Melanjutkan dari checkpoint: {len(predictions)}/{len(df)} unggahan sudah diprediksi.")
        except Exception as e:
            print(f"Gagal membaca checkpoint: {e}. Memulai dari awal.")

    # Prepare batches of unpredicted items
    items_to_process = []
    for _, row in df.iterrows():
        pid = str(row["post_id"])
        if pid not in predictions:
            txt = str(row[text_col])[:400] # clamp length
            items_to_process.append({"post_id": pid, "text": txt})

    total_unprocessed = len(items_to_process)
    print(f"Sisa yang perlu diproses: {total_unprocessed} unggahan")

    if total_unprocessed > 0:
        batch_size = args.batch_size
        num_batches = (total_unprocessed + batch_size - 1) // batch_size
        
        for i in range(num_batches):
            batch = items_to_process[i * batch_size : (i + 1) * batch_size]
            print(f"Memproses Batch {i+1}/{num_batches} ({len(batch)} tweet)...", end="", flush=True)
            
            try:
                results = call_gemini_batch(batch, api_key, model_name=args.model)
                for item in results:
                    pid = str(item.get("post_id", ""))
                    sent = str(item.get("sentimen", "netral")).lower().strip()
                    if sent not in ["negatif", "positif", "netral"]:
                        # fallback normalizer
                        if "neg" in sent:
                            sent = "negatif"
                        elif "pos" in sent:
                            sent = "positif"
                        else:
                            sent = "netral"
                    predictions[pid] = sent
                
                print(" Berhasil!")
                
                # Save checkpoint after each batch
                with open(args.checkpoint, "w") as f:
                    json.dump(predictions, f)
                
                # Polite rate-limiting sleep (0.8s)
                time.sleep(0.8)
            except Exception as e:
                print(f"\nError pada batch {i+1}: {e}")
                # Save whatever we have so far
                with open(args.checkpoint, "w") as f:
                    json.dump(predictions, f)
                raise

    # Format final predictions to DataFrame
    df["sentimen_pred"] = df["post_id"].astype(str).map(predictions)
    
    # Check if any missing
    missing_cnt = df["sentimen_pred"].isnull().sum()
    if missing_cnt > 0:
        print(f"Peringatan: terdapat {missing_cnt} baris tanpa prediksi, mengisi dengan 'netral'.")
        df["sentimen_pred"] = df["sentimen_pred"].fillna("netral")

    output_df = df[["post_id", "sentimen_pred"]]
    output_df.to_csv(args.output, index=False)
    print(f"\nSelesai! File prediksi disimpan di: {args.output}")
    print("Distribusi Sentimen Hasil Prediksi:")
    print(output_df["sentimen_pred"].value_counts())

if __name__ == "__main__":
    main()
