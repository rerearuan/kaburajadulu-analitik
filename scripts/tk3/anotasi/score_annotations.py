"""Hitung hasil anotasi TK-3.

Audit:  python score_annotations.py audit audit_relevansi_joshua.csv audit_relevansi_salomo_40.csv [audit_kunci_model_JANGAN_DIBUKA.csv]
Gold:   python score_annotations.py gold gold_sentimen_joshua.csv gold_sentimen_salomo.csv  [-> gold_sentimen_gabungan.csv]
"""
import csv, math, sys
from collections import Counter


def load(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["post_id"]: r for r in csv.DictReader(f)}


def norm(v):
    return (v or "").strip().lower()


def kappa(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x and y]
    n = len(pairs)
    if not n:
        return float("nan"), 0
    po = sum(x == y for x, y in pairs) / n
    ca, cb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return ((po - pe) / (1 - pe) if pe < 1 else 1.0), n


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def audit(main_p, second_p, key_p=None):
    A = load(main_p)
    rel = [norm(r["relevan"]) for r in A.values()]
    ya, tidak, ragu = rel.count("ya"), rel.count("tidak"), rel.count("ragu")
    n = ya + tidak
    lo, hi = wilson(ya, n)
    print(f"Terisi: ya={ya} tidak={tidak} ragu={ragu} kosong={rel.count('')}")
    print(f"Presisi = {ya}/{n} = {ya / n:.3f} (95% CI Wilson {lo:.3f}-{hi:.3f})" if n else "Belum ada label")
    print("Kode alasan 'tidak':", dict(Counter(norm(r["kode_alasan"]).upper() for r in A.values() if norm(r["relevan"]) == "tidak")))
    B = load(second_p)
    ids = [i for i in B if i in A]
    k, m = kappa([norm(A[i]["relevan"]) for i in ids], [norm(B[i]["relevan"]) for i in ids])
    print(f"Cohen's kappa relevansi (n={m}): {k:.3f}")
    if key_p:
        K = load(key_p)
        for lab, mod in [("isu_kerja", "model_isu_kerja"), ("aspirasi_pribadi", "model_aspirasi_pribadi"), ("wacana_luar_negeri", "model_wacana_luar_negeri")]:
            tp = fp = fn = 0
            for i, r in A.items():
                g, p = norm(r[lab]), norm(K.get(i, {}).get(mod, ""))
                if g not in ("0", "1") or p not in ("0", "1"):
                    continue
                tp += g == p == "1"; fp += (p == "1" and g == "0"); fn += (p == "0" and g == "1")
            P = tp / (tp + fp) if tp + fp else float("nan"); R = tp / (tp + fn) if tp + fn else float("nan")
            F = 2 * P * R / (P + R) if P + R else float("nan")
            print(f"Label RQ {lab}: precision={P:.3f} recall={R:.3f} F1={F:.3f} (tp={tp}, fp={fp}, fn={fn})")


def gold(a_p, b_p, out="gold_sentimen_gabungan.csv"):
    A, B = load(a_p), load(b_p)
    ids = [i for i in A if i in B]
    va = [norm(A[i]["sentimen"]) for i in ids]
    vb = [norm(B[i]["sentimen"]) for i in ids]
    ok = lambda v: v in ("positif", "negatif", "netral")
    k, n = kappa([x if ok(x) and ok(y) else "" for x, y in zip(va, vb)], [y if ok(x) and ok(y) else "" for x, y in zip(va, vb)])
    print(f"Cohen's kappa sentimen (n={n}, tanpa 'ragu'): {k:.3f}")
    print("Sebaran Joshua:", dict(Counter(va)), " Salomo:", dict(Counter(vb)))
    rows = []
    for i, x, y in zip(ids, va, vb):
        rows.append({"post_id": i, "text_raw": A[i]["text_raw"], "joshua": x, "salomo": y,
                     "sepakat": "ya" if x == y else "tidak", "final": x if x == y else ""})
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"Tidak sepakat: {sum(r['sepakat'] == 'tidak' for r in rows)} baris -> diskusikan, isi kolom 'final' di {out}")


if __name__ == "__main__":
    mode = sys.argv[1]
    audit(*sys.argv[2:]) if mode == "audit" else gold(*sys.argv[2:])
