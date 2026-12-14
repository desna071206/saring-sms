# Saring SMS: website klasifikasi SMS spam Bahasa Indonesia

UAS Machine Learning. Website Flask yang memuat model TF-IDF + Naive Bayes, Logistic Regression, dan SVM hasil notebook,
lalu menampilkan prediksi, perbandingan ketiga model, dan kata yang paling memengaruhi keputusan.

## Fitur
- **Periksa SMS**: pilih satu model atau bandingkan ketiganya. Ada probabilitas per kelas, jumlah model yang sepakat, dan kata penentu yang disorot di dalam SMS.
- **Unggah CSV**: prediksi banyak SMS sekaligus, ringkasan per kelas, dan unduh hasil sebagai CSV.
- **Evaluasi model**: tabel metrik, grafik perbandingan, confusion matrix, dan parameter terbaik (dibaca dari `models/metadata.json`).
- **Cara kerja**: penjelasan platform, alur data, dan batasan.
- **API JSON**: `POST /api/predict`.
- Validasi input (kosong, terlalu panjang, hanya simbol), penanganan error, dan proteksi dasar (batas ukuran file, escape HTML, anti CSV injection).

## Struktur
```
app.py              backend Flask
preprocessing.py    clean_text (WAJIB sama dengan yang dipakai saat training)
models/             nb.joblib, lr.joblib, svm.joblib, metadata.json  (dari notebook)
templates/ static/  tampilan
tests/              unit test (pytest)
uji_skenario.py     membuat tabel uji untuk dokumentasi
```

## Langkah 1. Siapkan model dari notebook
1. Jalankan `UAS_Klasifikasi_SMS_Spam_Indonesia.ipynb` sampai selesai, lalu ambil `deploy_package.zip`.
2. Salin isi `models/` dari zip ke folder `models/` di proyek ini.
3. Salin `preprocessing.py` dari zip ke folder utama proyek (menimpa yang ada).
4. Lihat baris `Versi scikit-learn: X.Y.Z` di output notebook, lalu tulis versi itu di `requirements.txt`
   (contoh: `scikit-learn==1.6.1`). Versi yang berbeda bisa membuat model gagal dimuat.

## Langkah 2. Jalankan di komputer sendiri
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python app.py                      # buka http://localhost:5000
```

## Pengujian
```bash
pytest -q                # 22 unit test (memakai model mini buatan sendiri, tidak butuh model asli)
python uji_skenario.py   # skenario uji dengan model asli, hasil tabel di hasil_uji.md
```

## Deploy ke Render (gratis, mendapat tautan publik)
1. Unggah proyek ke repositori GitHub. Pastikan folder `models/` dan `preprocessing.py` ikut terunggah.
2. Di render.com pilih **New > Web Service**, hubungkan repositori.
3. Isi: Build Command `pip install -r requirements.txt`, Start Command `gunicorn app:app --workers 1 --timeout 60`.
   Tambahkan environment variable `PYTHON_VERSION` = `3.11.9`. (File `render.yaml` sudah berisi pengaturan ini.)
4. Setelah deploy selesai, buka tautan yang diberikan Render dan cek `/health`.

Catatan: layanan gratis biasanya "tertidur" saat lama tidak diakses, sehingga permintaan pertama bisa lambat.
Buka tautannya beberapa menit sebelum merekam video atau sebelum dosen menilai.
Alternatif: PythonAnywhere (akun gratis, Flask didukung).

## API
```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "Selamat anda menang hadiah, klik link ini", "model": "svm"}'
```
`model`: `semua` (default), `nb`, `lr`, atau `svm`. Kode status: 200 berhasil, 400 permintaan salah, 422 teks tidak valid, 503 model belum dimuat.

## Masalah umum
| Gejala | Penyebab dan solusi |
|---|---|
| Banner "Model belum tersedia" | File di `models/` belum disalin. Lihat Langkah 1. |
| `ModuleNotFoundError: preprocessing` saat memuat model | `preprocessing.py` tidak sejajar dengan `app.py`. |
| Banner versi scikit-learn berbeda | Samakan versi di `requirements.txt` dengan versi di notebook. |
| Kolom teks CSV salah terbaca | Ganti nama kolom menjadi `teks`. |
