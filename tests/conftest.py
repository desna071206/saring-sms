import json
import sys
from pathlib import Path

import joblib
import pytest
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from preprocessing import clean_text  # noqa: E402

NORMAL = ["besok rapat jam 9 di kampus ya", "nanti malam jadi makan di rumah nenek", "tugas dikumpulkan hari jumat kirim ke dosen",
          "aku sudah di depan rumah kamu", "jangan lupa bawa laporan besok pagi", "kamu dimana sekarang aku jemput jam 6",
          "terima kasih ya sudah membantu kemarin", "kuliah hari ini dibatalkan kabari teman"]
SPAM = ["selamat anda menang hadiah uang tunai hubungi 081234567890", "klik http://bit.ly/x untuk bonus gratis sekarang",
        "akun bank anda diblokir verifikasi di www.bank-aman.com", "anda terpilih mendapat hadiah juta transfer biaya admin",
        "pulsa anda habis klik link untuk hadiah gratis", "selamat nomor anda terpilih hadiah undian hubungi segera",
        "transfer sekarang untuk klaim hadiah anda", "verifikasi akun anda klik tautan berikut sekarang"]
PROMO = ["promo akhir tahun diskon 50% semua menu", "beli 1 gratis 1 khusus hari ini", "paket data murah 20 gb hanya 50000",
         "flash sale diskon besar semua produk fashion", "diskon spesial akhir pekan berlaku sampai besok",
         "promo cashback belanja online stok terbatas", "gratis ongkir semua produk promo hari ini", "diskon 70% tebus murah hari ini saja"]


def _build(model_dir: Path):
    X = (NORMAL + SPAM + PROMO) * 3
    y = ([0] * len(NORMAL) + [1] * len(SPAM) + [2] * len(PROMO)) * 3
    tf = lambda: TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), sublinear_tf=True)  # noqa: E731
    models = {
        "nb": Pipeline([("tfidf", tf()), ("clf", MultinomialNB(alpha=0.1))]),
        "lr": Pipeline([("tfidf", tf()), ("clf", LogisticRegression(max_iter=1000, C=10))]),
        "svm": Pipeline([("tfidf", tf()), ("clf", CalibratedClassifierCV(LinearSVC(), cv=3))]),
    }
    model_dir.mkdir(parents=True, exist_ok=True)
    for key, m in models.items():
        m.fit(X, y)
        joblib.dump(m, model_dir / f"{key}.joblib")
    metrics = {n: {"CV F1-macro": 0.9, "Accuracy": 0.95, "Precision (macro)": 0.94, "Recall (macro)": 0.93,
                   "F1 (macro)": f1, "F1 (weighted)": 0.95, "Waktu latih (s)": 0.1, "Prediksi (ms/SMS)": 0.2}
               for n, f1 in [("SVM", 0.95), ("Logistic Regression", 0.93), ("Naive Bayes", 0.9)]}
    meta = {"sklearn_version": sklearn.__version__, "dataset": "data uji", "label_names": {"0": "normal", "1": "spam", "2": "promo"},
            "n_train": 100, "n_test": 25, "model_terbaik": "SVM", "metrics": metrics,
            "best_params": {"SVM": {"clf__C": "1"}},
            "confusion_matrix": {n: [[8, 0, 0], [1, 7, 0], [0, 1, 7]] for n in metrics}}
    (model_dir / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("models")
    _build(d)
    return d


@pytest.fixture()
def client(model_dir):
    from app import create_app
    app = create_app(model_dir)
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def client_tanpa_model(tmp_path):
    from app import create_app
    app = create_app(tmp_path / "kosong")
    app.config["TESTING"] = True
    return app.test_client()
