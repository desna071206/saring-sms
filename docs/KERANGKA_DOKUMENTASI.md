# Kerangka dokumentasi UAS (PDF dan video)

Dosen meminta empat bagian: platform, integrasi model, cara kerja antarmuka, dan hasil pengujian. Urutan di bawah mengikuti rubrik.

## PDF (sekitar 8 sampai 12 halaman)
1. **Identitas dan tautan.** Nama, NIM, kelas, judul, tautan website (Render), tautan Google Drive.
2. **Platform yang dipilih (15%).** Website dengan Flask. Alasan: model scikit-learn dimuat langsung lewat joblib, input berupa teks cocok untuk form web, bisa diakses lewat tautan tanpa instalasi, dan lebih fleksibel daripada Streamlit (banyak halaman, API, unggah CSV). Bandingkan singkat dengan desktop, mobile, dan IoT.
3. **Model dan dataset.** Dataset SMS Spam Indonesia (jumlah data, tiga kelas), preprocessing, TF-IDF, tiga algoritma, hasil tuning, tabel metrik, dan confusion matrix. Ambil dari halaman Evaluasi.
4. **Integrasi model (25%).** Diagram alur: input, `clean_text`, TF-IDF, model, probabilitas, vonis. Jelaskan `joblib`, `preprocessing.py` yang dipakai bersama, dan bukti hasil web sama dengan notebook (sel verifikasi di notebook).
5. **Antarmuka (20%).** Screenshot tiap halaman dan penjelasan fungsi: form periksa SMS, hasil dengan kata yang disorot, perbandingan 3 model, unggah CSV, evaluasi.
6. **Fungsionalitas dan kinerja (20%).** Validasi input, penanganan error, waktu respons, batas ukuran file.
7. **Testing dan debugging (10%).** Tempel isi `hasil_uji.md`, lalu tabel bug (contoh di bawah) dan hasil `pytest`.
8. **Keterbatasan dan pengembangan lanjutan.**
9. **Lampiran.** Struktur folder dan cara menjalankan.

### Tabel bug (isi dengan bug yang benar-benar Anda temui)
Contoh dari pengembangan website ini:

| Bug | Penyebab | Perbaikan |
|---|---|---|
| CSV satu kolom terbaca salah (kolom `teks` terbelah jadi `eks`) | Deteksi delimiter otomatis pandas menganggap huruf "t" sebagai pemisah | Delimiter dibatasi ke koma, titik koma, tab, dan pipa |
| Input hanya simbol atau aksara non-Latin menghasilkan prediksi acak | Teks kosong setelah preprocessing | Ditolak dengan kode 422 dan pesan jelas |
| Model gagal dimuat di server | Versi scikit-learn server berbeda dengan versi training | Versi dicatat di `metadata.json`, banner peringatan, dan dipasang di `requirements.txt` |

## Video (5 sampai 7 menit)
1. (0:30) Perkenalan: judul, dataset, tujuan.
2. (0:45) Platform: kenapa Flask. Tunjukkan struktur folder sebentar.
3. (1:30) Integrasi: tunjukkan `app.py` bagian memuat model dan endpoint `/api/predict`, serta `preprocessing.py`.
4. (2:00) Demo antarmuka di tautan publik: SMS penipuan, promosi, biasa. Bandingkan 3 model, tunjukkan kata yang disorot, lalu unggah CSV dan unduh hasil. Buka halaman Evaluasi.
5. (1:00) Pengujian: jalankan `pytest -q` dan `python uji_skenario.py`, tunjukkan input kosong ditolak.
6. (0:30) Kesimpulan dan keterbatasan.
