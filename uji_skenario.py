"""Menjalankan skenario uji pada website dan menulis tabelnya ke hasil_uji.md.

Pakai: python uji_skenario.py
Hasilnya bisa ditempel ke bagian "Testing dan Debugging" di dokumentasi PDF.
"""
import io
import sys

from app import create_app

app = create_app()
client = app.test_client()
if not app.extensions["store"].ready:
    sys.exit("Model belum ada di folder models/. Salin hasil notebook dulu.")

# (kategori, input, yang diharapkan). Harapan "-" berarti kasus ambigu: hasilnya hanya dicatat.
KASUS = [
    ("SMS penipuan jelas", "Selamat! Nomor Anda terpilih mendapat hadiah Rp 50.000.000 dari Telkomsel. Hubungi 081234567890 sekarang.", "spam"),
    ("Phishing dengan tautan", "Akun bank Anda diblokir. Segera verifikasi di www.bank-aman.com agar tidak ditutup.", "spam"),
    ("Promosi jelas", "Promo akhir tahun! Diskon 50% semua menu, berlaku sampai 31 Desember.", "promo"),
    ("SMS pribadi biasa", "Besok rapat jam 9 di ruang dosen ya, jangan lupa bawa laporan.", "normal"),
    ("SMS pribadi dengan singkatan", "yg tadi gk jadi ya, aku jemput jam 6 aja", "normal"),
    ("Huruf kapital semua", "SELAMAT!!! ANDA MENANG HADIAH UANG TUNAI, KLIK SEKARANG", "spam"),
    ("Kasus ambigu: kode OTP", "Kode OTP Anda 482913. Jangan berikan kode ini kepada siapa pun.", "-"),
    ("Kasus ambigu: bahasa Inggris", "Congratulations, you won a free prize. Click here to claim.", "-"),
    ("Emoji dan teks", "Halo 😀 nanti malam jadi makan bareng kan?", "-"),
    ("Tag HTML (uji keamanan)", "<script>alert(1)</script> hadiah gratis klik", "diterima"),
    ("Input kosong", "", "ditolak 422"),
    ("Hanya spasi", "     ", "ditolak 422"),
    ("Hanya simbol", "!!! ??? ###", "ditolak 422"),
    ("Terlalu panjang (>1000 karakter)", "halo " * 250, "ditolak 422"),
]


def jalankan():
    baris = []
    for i, (kategori, teks, harap) in enumerate(KASUS, 1):
        r = client.post("/api/predict", json={"text": teks, "model": "semua"})
        d = r.get_json()
        if r.status_code == 200:
            v = d["verdict"]
            aktual = f"{v['label']} ({v['confidence'] * 100:.0f}%, {v['agree']}/{v['total']} model sepakat)"
            if harap in ("-", "diterima"):
                status = "Dicatat" if harap == "-" else "Lulus"
            else:
                status = "Lulus" if v["label"] == harap else "Gagal"
        else:
            aktual = f"ditolak {r.status_code}: {d['error']}"
            status = "Lulus" if harap == f"ditolak {r.status_code}" else "Gagal"
        tampil = teks if len(teks) <= 60 else teks[:57] + "..."
        tampil = tampil.replace("|", "\\|") if tampil.strip() else "(kosong)"
        baris.append((i, kategori, tampil, harap, aktual, status))

    def batch(isi, nama="data.csv"):
        return client.post("/batch", data={"file": (io.BytesIO(isi.encode()), nama), "model": "svm"},
                           content_type="multipart/form-data")

    ekstra = [
        ("Batch: CSV valid", "teks\nselamat anda menang hadiah\nbesok rapat jam 9\n", "data.csv", 200),
        ("Batch: ekstensi bukan .csv", "teks\nhalo", "data.txt", 400),
        ("Batch: file kosong", "", "data.csv", 400),
    ]
    for kategori, isi, nama, harap in ekstra:
        r = batch(isi, nama)
        baris.append((len(baris) + 1, kategori, f"file {nama}", f"HTTP {harap}", f"HTTP {r.status_code}",
                      "Lulus" if r.status_code == harap else "Gagal"))
    return baris


def main():
    baris = jalankan()
    tabel = ["| No | Kategori | Input | Diharapkan | Hasil aktual | Status |", "|---|---|---|---|---|---|"]
    tabel += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in baris]
    lulus = sum(1 for b in baris if b[5] == "Lulus")
    gagal = sum(1 for b in baris if b[5] == "Gagal")
    ringkas = f"\nLulus: {lulus}, Gagal: {gagal}, Dicatat (ambigu): {len(baris) - lulus - gagal}\n"
    isi = "\n".join(tabel) + "\n" + ringkas
    open("hasil_uji.md", "w", encoding="utf-8").write(isi)
    print(isi)


if __name__ == "__main__":
    main()
