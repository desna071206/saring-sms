import io
import math

SPAM_SMS = "Selamat anda menang hadiah uang tunai, klik http://bit.ly/x dan hubungi 081234567890"


def post(client, **kw):
    return client.post("/api/predict", json=kw)


# ---------- halaman ----------
def test_halaman_utama_dan_lainnya(client):
    for path in ["/", "/batch", "/evaluasi", "/tentang"]:
        r = client.get(path)
        assert r.status_code == 200, path
    assert "Periksa SMS" in client.get("/").get_data(as_text=True)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.get_json()["models"] == ["lr", "nb", "svm"]


def test_halaman_tidak_ada_memberi_404_ramah(client):
    r = client.get("/tidak-ada")
    assert r.status_code == 404 and "Halaman tidak ditemukan" in r.get_data(as_text=True)


def test_halaman_evaluasi_menampilkan_metrik(client):
    html = client.get("/evaluasi").get_data(as_text=True)
    assert "Confusion matrix" in html and "Logistic Regression" in html


# ---------- API prediksi ----------
def test_prediksi_semua_model(client):
    d = post(client, text=SPAM_SMS, model="semua").get_json()
    assert d["ok"] and d["verdict"]["label"] == "spam"
    assert [m["key"] for m in d["models"]] == ["nb", "lr", "svm"]
    for m in d["models"]:
        assert math.isclose(sum(m["probs"].values()), 1.0, abs_tol=1e-6)
    assert d["verdict"]["agree"] <= d["verdict"]["total"] == 3


def test_prediksi_satu_model(client):
    d = post(client, text=SPAM_SMS, model="svm").get_json()
    assert d["ok"] and len(d["models"]) == 1 and d["models"][0]["key"] == "svm"


def test_penjelasan_kata_menyorot_kata_penting(client):
    d = post(client, text=SPAM_SMS).get_json()
    hot = [s["t"].lower() for s in d["explain"]["segments"] if s["hot"] and not s["t"].isspace()]
    assert hot, "harus ada kata yang disorot"
    assert "".join(s["t"] for s in d["explain"]["segments"]) == SPAM_SMS


def test_input_kosong_ditolak(client):
    for teks in ["", "   ", "\n\t"]:
        r = post(client, text=teks)
        assert r.status_code == 422 and "kosong" in r.get_json()["error"]


def test_input_hanya_simbol_ditolak(client):
    for teks in ["!!! ??? ###", "你好 ｈａｌｏ"]:  # simbol, atau aksara non-Latin yang tidak dikenali preprocessing
        r = post(client, text=teks)
        assert r.status_code == 422 and "simbol" in r.get_json()["error"]


def test_input_terlalu_panjang_ditolak(client):
    assert post(client, text="halo " * 400).status_code == 422


def test_tipe_data_salah_dan_json_rusak(client):
    assert post(client, text=12345).status_code == 422
    assert post(client, text=None).status_code == 422
    r = client.post("/api/predict", data="bukan json", content_type="application/json")
    assert r.status_code == 400
    assert client.post("/api/predict", data="x=1").status_code == 400


def test_model_tidak_dikenal(client):
    r = post(client, text="halo", model="xgboost")
    assert r.status_code == 400


def test_karakter_khusus_dan_unicode_tidak_membuat_error(client):
    for teks in ["Halo 😀 apa kabar?", "<script>alert(1)</script> hadiah", "SELAMAT!!! Rp 1.000.000,-", "a" * 900]:
        assert post(client, text=teks).status_code == 200, teks


def test_api_tanpa_model_memberi_503(client_tanpa_model):
    assert post(client_tanpa_model, text="halo").status_code == 503
    r = client_tanpa_model.get("/")
    assert r.status_code == 200 and "Model belum tersedia" in r.get_data(as_text=True)


# ---------- batch CSV ----------
def upload(client, content, name="data.csv", model="svm"):
    data = {"file": (io.BytesIO(content.encode("utf-8")), name), "model": model}
    return client.post("/batch", data=data, content_type="multipart/form-data")


def test_batch_berhasil_dan_bisa_diunduh(client):
    csv = "teks\n" + "\n".join([f'"{SPAM_SMS}"', '"besok rapat jam 9 di kampus ya"', '"promo diskon 50% semua menu"'])
    r = upload(client, csv)
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "Hasil dari 3 SMS" in html
    token = html.split("/unduh/")[1].split('"')[0]
    d = client.get(f"/unduh/{token}")
    assert d.status_code == 200 and "text/csv" in d.mimetype
    isi = d.get_data(as_text=True)
    assert "prediksi" in isi.splitlines()[0] and len(isi.strip().splitlines()) == 4


def test_batch_csv_satu_kolom_tanpa_nama_umum(client):
    r = upload(client, "isi_pesan_panjang\nselamat anda menang hadiah\nbesok rapat jam 9\n")
    assert r.status_code == 200 and "Hasil dari 2 SMS" in r.get_data(as_text=True)


def test_batch_baris_kosong_dilewati_dan_simbol_tidak_dianalisis(client):
    r = upload(client, 'teks\n"halo besok rapat"\n""\n"!!!"\n')
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "tidak dianalisis" in html and "1 baris kosong dilewati" in html


def test_batch_validasi_file(client):
    assert upload(client, "teks\nhalo", name="data.txt").status_code == 400
    assert upload(client, "").status_code == 400
    r = client.post("/batch", data={"model": "svm"}, content_type="multipart/form-data")
    assert r.status_code == 400 and "Pilih file CSV" in r.get_data(as_text=True)


def test_batch_file_terlalu_besar(client):
    big = "teks\n" + ("halo dunia\n" * 300000)
    assert upload(client, big).status_code == 413


def test_batch_html_di_isi_sms_di_escape(client):
    html = upload(client, 'teks\n"<script>alert(1)</script> hadiah"\n').get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_batch_csv_injection_dinetralkan(client):
    html = upload(client, 'teks\n"=HYPERLINK(""http://x.com"") hadiah gratis"\n').get_data(as_text=True)
    token = html.split("/unduh/")[1].split('"')[0]
    isi = client.get(f"/unduh/{token}").get_data(as_text=True)
    assert "'=HYPERLINK" in isi


def test_unduh_token_tidak_valid(client):
    assert client.get("/unduh/../../etc/passwd").status_code == 404
    assert client.get("/unduh/abc").status_code == 404
    assert client.get("/unduh/" + "0" * 32).status_code == 404
