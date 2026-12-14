| No | Kategori | Input | Diharapkan | Hasil aktual | Status |
|---|---|---|---|---|---|
| 1 | SMS penipuan jelas | Selamat! Nomor Anda terpilih mendapat hadiah Rp 50.000.00... | spam | spam (96%, 3/3 model sepakat) | Lulus |
| 2 | Phishing dengan tautan | Akun bank Anda diblokir. Segera verifikasi di www.bank-am... | spam | spam (77%, 3/3 model sepakat) | Lulus |
| 3 | Promosi jelas | Promo akhir tahun! Diskon 50% semua menu, berlaku sampai ... | promo | promo (88%, 3/3 model sepakat) | Lulus |
| 4 | SMS pribadi biasa | Besok rapat jam 9 di ruang dosen ya, jangan lupa bawa lap... | normal | normal (99%, 3/3 model sepakat) | Lulus |
| 5 | SMS pribadi dengan singkatan | yg tadi gk jadi ya, aku jemput jam 6 aja | normal | normal (99%, 3/3 model sepakat) | Lulus |
| 6 | Huruf kapital semua | SELAMAT!!! ANDA MENANG HADIAH UANG TUNAI, KLIK SEKARANG | spam | spam (97%, 3/3 model sepakat) | Lulus |
| 7 | Kasus ambigu: kode OTP | Kode OTP Anda 482913. Jangan berikan kode ini kepada siap... | - | normal (78%, 3/3 model sepakat) | Dicatat |
| 8 | Kasus ambigu: bahasa Inggris | Congratulations, you won a free prize. Click here to claim. | - | promo (64%, 3/3 model sepakat) | Dicatat |
| 9 | Emoji dan teks | Halo 😀 nanti malam jadi makan bareng kan? | - | normal (98%, 3/3 model sepakat) | Dicatat |
| 10 | Tag HTML (uji keamanan) | <script>alert(1)</script> hadiah gratis klik | diterima | spam (96%, 3/3 model sepakat) | Lulus |
| 11 | Input kosong | (kosong) | ditolak 422 | ditolak 422: Isi SMS tidak boleh kosong. | Lulus |
| 12 | Hanya spasi | (kosong) | ditolak 422 | ditolak 422: Isi SMS tidak boleh kosong. | Lulus |
| 13 | Hanya simbol | !!! ??? ### | ditolak 422 | ditolak 422: SMS tidak berisi kata yang bisa dianalisis. Tulis teks, bukan hanya simbol. | Lulus |
| 14 | Terlalu panjang (>1000 karakter) | halo halo halo halo halo halo halo halo halo halo halo ha... | ditolak 422 | ditolak 422: Isi SMS terlalu panjang (maksimal 1000 karakter). | Lulus |
| 15 | Batch: CSV valid | file data.csv | HTTP 200 | HTTP 200 | Lulus |
| 16 | Batch: ekstensi bukan .csv | file data.txt | HTTP 400 | HTTP 400 | Lulus |
| 17 | Batch: file kosong | file data.csv | HTTP 400 | HTTP 400 | Lulus |

Lulus: 14, Gagal: 0, Dicatat (ambigu): 3
