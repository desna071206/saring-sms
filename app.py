"""Website Flask: klasifikasi SMS spam Bahasa Indonesia (TF-IDF + NB / LR / SVM)."""
import csv
import io
import json
import logging
import os
import re
import tempfile
import time
import uuid
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

# preprocessing.py harus ada di folder yang sama: model .joblib merujuk ke clean_text di sini
from preprocessing import clean_text

BASE_DIR = Path(__file__).resolve().parent

MODEL_NAMES = {"nb": "Naive Bayes", "lr": "Logistic Regression", "svm": "SVM"}
MAX_TEXT_CHARS = 1000
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_BATCH_ROWS = 5000
PREVIEW_ROWS = 100
LOW_CONFIDENCE = 0.60
BATCH_TTL_SECONDS = 3600
TEXT_COLUMN_HINTS = ("teks", "text", "sms", "pesan", "message", "isi", "konten")

log = logging.getLogger("sms-spam")
_WORD_SPLIT = re.compile(r"(\s+)")


class ModelStore:
    """Memuat model + metadata sekali saat aplikasi start."""

    def __init__(self, model_dir):
        self.model_dir = Path(model_dir)
        self.models = {}
        self.meta = {}
        self.errors = []
        self._vocab = {}
        self._load()

    def _load(self):
        meta_path = self.model_dir / "metadata.json"
        if meta_path.exists():
            try:
                self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                self.errors.append(f"metadata.json tidak bisa dibaca: {exc}")
        else:
            self.errors.append("File metadata.json tidak ditemukan.")

        for key in MODEL_NAMES:
            path = self.model_dir / f"{key}.joblib"
            if not path.exists():
                self.errors.append(f"File {path.name} tidak ditemukan di {self.model_dir}.")
                continue
            try:
                self.models[key] = joblib.load(path)
            except Exception as exc:  # noqa: BLE001
                self.errors.append(f"Gagal memuat {path.name}: {exc}")

        lr = self.models.get("lr")
        if lr is not None:
            try:
                self._vocab["lr"] = np.asarray(lr.named_steps["tfidf"].get_feature_names_out())
            except Exception:  # noqa: BLE001
                self._vocab.pop("lr", None)

    # ------------------------------------------------------------ info
    @property
    def ready(self):
        return bool(self.models)

    @property
    def label_names(self):
        return self.meta.get("label_names", {})

    def label(self, cls):
        return self.label_names.get(str(cls), str(cls))

    @property
    def class_names(self):
        for model in self.models.values():
            return [self.label(c) for c in model.classes_]
        return []

    @property
    def best_key(self):
        best = self.meta.get("model_terbaik")
        for key, name in MODEL_NAMES.items():
            if name == best and key in self.models:
                return key
        return "svm" if "svm" in self.models else next(iter(self.models), None)

    @property
    def version_warning(self):
        trained = self.meta.get("sklearn_version")
        if trained and trained != sklearn.__version__:
            return (f"Model dilatih dengan scikit-learn {trained}, sedangkan server memakai "
                    f"{sklearn.__version__}. Samakan versinya di requirements.txt.")
        return None

    # ------------------------------------------------------------ prediksi
    def _proba(self, key, texts):
        model = self.models[key]
        classes = list(model.classes_)
        if hasattr(model, "predict_proba"):
            return classes, model.predict_proba(texts)
        pred = model.predict(texts)
        proba = np.zeros((len(texts), len(classes)))
        for i, p in enumerate(pred):
            proba[i, classes.index(p)] = 1.0
        return classes, proba

    def predict_text(self, text, which="semua"):
        keys = list(self.models) if which == "semua" else [which]
        results, mean_probs = [], {}
        for key in keys:
            classes, proba = self._proba(key, [text])
            names = [self.label(c) for c in classes]
            probs = {n: float(p) for n, p in zip(names, proba[0])}
            top = max(probs, key=probs.get)
            results.append({"key": key, "name": MODEL_NAMES[key], "label": top,
                            "confidence": probs[top], "probs": probs})
            for n, p in probs.items():
                mean_probs[n] = mean_probs.get(n, 0.0) + p / len(keys)

        verdict_label = max(mean_probs, key=mean_probs.get)
        verdict = {
            "label": verdict_label,
            "confidence": mean_probs[verdict_label],
            "agree": sum(1 for r in results if r["label"] == verdict_label),
            "total": len(results),
            "low_confidence": mean_probs[verdict_label] < LOW_CONFIDENCE,
        }
        return {"ok": True, "text": text, "verdict": verdict, "models": results,
                "classes": self.class_names, "explain": self.explain(text, verdict_label)}

    def explain(self, text, target_label, top_n=6):
        """Kata yang paling mendorong prediksi ke kelas target menurut Logistic Regression."""
        lr = self.models.get("lr")
        vocab = self._vocab.get("lr")
        if lr is None or vocab is None:
            return None
        try:
            tfidf, clf = lr.named_steps["tfidf"], lr.named_steps["clf"]
            classes = list(clf.classes_)
            idx = next(i for i, c in enumerate(classes) if self.label(c) == target_label)
            coef = clf.coef_
            row = (coef[0] if idx == 1 else -coef[0]) if coef.shape[0] == 1 else coef[idx]
            vec = tfidf.transform([text]).tocsr()
        except Exception:  # noqa: BLE001
            return None

        scores = [(float(v * row[j]), vocab[j]) for j, v in zip(vec.indices, vec.data)]
        scores = sorted((s for s in scores if s[0] > 0), reverse=True)[:top_n]
        if not scores:
            return None
        terms = [t for _, t in scores]
        hot_words = {w for t in terms for w in t.split()}
        return {"label": target_label, "model": MODEL_NAMES["lr"], "terms": terms,
                "segments": build_segments(text, hot_words)}

    def predict_batch(self, key, texts):
        classes, proba = self._proba(key, texts)
        names = [self.label(c) for c in classes]
        idx = proba.argmax(axis=1)
        return names, [names[i] for i in idx], proba[np.arange(len(idx)), idx], proba


def build_segments(text, hot_words):
    segs = []
    for part in _WORD_SPLIT.split(text):
        if part == "":
            continue
        hot = (not part.isspace()) and any(w in hot_words for w in clean_text(part).split())
        segs.append({"t": part, "hot": hot})
    for i in range(1, len(segs) - 1):  # spasi di antara dua kata terpilih ikut disorot
        if segs[i]["t"].isspace() and segs[i - 1]["hot"] and segs[i + 1]["hot"]:
            segs[i]["hot"] = True
    return segs


# ---------------------------------------------------------------- helpers batch
def decode_bytes(raw):
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def read_csv_text(content):
    """Baca CSV dengan delimiter terbatas (koma, titik koma, tab, pipa) agar CSV satu kolom tidak salah terbaca."""
    try:
        sep = csv.Sniffer().sniff(content[:4096], delimiters=",;\t|").delimiter
    except csv.Error:
        sep = ","
    return pd.read_csv(io.StringIO(content), sep=sep, dtype=str, keep_default_na=False)


def pick_text_column(df):
    lowered = {str(c).strip().lower(): c for c in df.columns}
    for hint in TEXT_COLUMN_HINTS:
        if hint in lowered:
            return lowered[hint]
    return max(df.columns, key=lambda c: df[c].astype(str).str.len().mean())


def csv_safe(value):
    """Cegah CSV injection saat file dibuka di Excel."""
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def purge_old_batches(folder):
    now = time.time()
    for f in folder.glob("*.csv"):
        try:
            if now - f.stat().st_mtime > BATCH_TTL_SECONDS:
                f.unlink()
        except OSError:
            pass


def create_app(model_dir=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    app.config["JSON_AS_ASCII"] = False

    store = ModelStore(model_dir or os.environ.get("MODEL_DIR") or BASE_DIR / "models")
    app.extensions["store"] = store
    batch_dir = Path(tempfile.gettempdir()) / "saring_sms_batch"
    batch_dir.mkdir(exist_ok=True)

    @app.context_processor
    def inject_globals():
        notices = []
        if not store.ready:
            notices.append("Model belum tersedia. Salin isi folder models/ dari notebook ke folder models/ "
                           "di proyek ini, lalu jalankan ulang aplikasi.")
        elif store.errors:
            notices.extend(store.errors)
        if store.version_warning:
            notices.append(store.version_warning)
        return {"store": store, "model_names": MODEL_NAMES, "notices": notices}

    def api_error(message, status):
        return jsonify({"ok": False, "error": message}), status

    # ------------------------------------------------------------ halaman
    @app.get("/")
    def index():
        return render_template("index.html", max_chars=MAX_TEXT_CHARS)

    @app.get("/tentang")
    def tentang():
        return render_template("tentang.html")

    @app.get("/evaluasi")
    def evaluasi():
        meta = store.meta
        metrics = meta.get("metrics", {})
        best = max(metrics, key=lambda n: metrics[n].get("F1 (macro)", 0)) if metrics else None
        labels = list(meta.get("label_names", {}).values())
        matrices = []
        for name, cm in meta.get("confusion_matrix", {}).items():
            rows = []
            for i, row in enumerate(cm):
                total = sum(row) or 1
                rows.append({"label": labels[i] if i < len(labels) else str(i),
                             "cells": [{"n": v, "share": v / total, "diag": i == j}
                                       for j, v in enumerate(row)]})
            matrices.append({"name": name, "rows": rows})
        bar_metrics = ["Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)"]
        return render_template("evaluasi.html", meta=meta, metrics=metrics, best=best,
                               labels=labels, matrices=matrices, bar_metrics=bar_metrics)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok" if store.ready else "tanpa-model",
                        "models": sorted(store.models), "sklearn": sklearn.__version__})

    # ------------------------------------------------------------ API prediksi
    @app.post("/api/predict")
    def api_predict():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return api_error("Kirim JSON dengan field 'text'.", 400)
        text = payload.get("text")
        which = payload.get("model", "semua")

        if not store.ready:
            return api_error("Model belum dimuat di server.", 503)
        if not isinstance(text, str) or not text.strip():
            return api_error("Isi SMS tidak boleh kosong.", 422)
        text = text.strip()
        if len(text) > MAX_TEXT_CHARS:
            return api_error(f"Isi SMS terlalu panjang (maksimal {MAX_TEXT_CHARS} karakter).", 422)
        if which != "semua" and which not in MODEL_NAMES:
            return api_error("Model tidak dikenal. Pilih: semua, nb, lr, atau svm.", 400)
        if which != "semua" and which not in store.models:
            return api_error(f"Model {MODEL_NAMES[which]} belum tersedia di server.", 503)
        if not clean_text(text).strip():
            return api_error("SMS tidak berisi kata yang bisa dianalisis. Tulis teks, bukan hanya simbol.", 422)

        return jsonify(store.predict_text(text, which))

    # ------------------------------------------------------------ batch CSV
    def render_batch(status=200, **ctx):
        return render_template("batch.html", **ctx), status

    @app.route("/batch", methods=["GET", "POST"])
    def batch():
        if request.method == "GET":
            return render_batch(default_model=store.best_key)

        model_key = request.form.get("model") or store.best_key
        upload = request.files.get("file")

        def fail(msg):
            return render_batch(400, error=msg, default_model=model_key)

        if not store.ready:
            return render_batch(503, error="Model belum dimuat di server.", default_model=None)
        if model_key not in store.models:
            return fail("Model yang dipilih tidak tersedia.")
        if upload is None or not upload.filename:
            return fail("Pilih file CSV terlebih dahulu.")
        if not upload.filename.lower().endswith(".csv"):
            return fail("Format file harus .csv.")

        content = decode_bytes(upload.read())
        if not content.strip():
            return fail("File CSV kosong.")
        try:
            df = read_csv_text(content)
        except Exception:  # noqa: BLE001
            return fail("File CSV tidak bisa dibaca. Pastikan baris pertama berisi nama kolom.")
        if df.empty or len(df.columns) == 0:
            return fail("File CSV tidak berisi data.")

        col = pick_text_column(df)
        texts = df[col].astype(str).str.strip().str.slice(0, MAX_TEXT_CHARS)
        total_rows = len(texts)
        texts = texts[texts != ""]
        skipped_empty = total_rows - len(texts)
        if texts.empty:
            return fail(f"Kolom '{col}' tidak berisi teks.")
        truncated = len(texts) > MAX_BATCH_ROWS
        texts = texts.iloc[:MAX_BATCH_ROWS]

        cleaned_ok = texts.map(lambda t: bool(clean_text(t).strip()))
        valid = texts[cleaned_ok]
        names, labels, conf, proba = store.predict_batch(model_key, valid.tolist())

        out = pd.DataFrame({"no": range(1, len(texts) + 1), "teks": texts.values})
        out["prediksi"] = "tidak dianalisis"
        out["keyakinan_persen"] = np.nan
        mask = cleaned_ok.values
        out.loc[mask, "prediksi"] = labels
        out.loc[mask, "keyakinan_persen"] = np.round(conf * 100, 1)
        for i, name in enumerate(names):
            out[f"prob_{name}"] = np.nan
            out.loc[mask, f"prob_{name}"] = np.round(proba[:, i], 4)

        token = uuid.uuid4().hex
        purge_old_batches(batch_dir)
        to_save = out.copy()
        to_save["teks"] = to_save["teks"].map(csv_safe)
        to_save.to_csv(batch_dir / f"{token}.csv", index=False, encoding="utf-8-sig")

        counts = out["prediksi"].value_counts()
        summary = [{"label": lbl, "n": int(n), "pct": round(n / len(out) * 100, 1)}
                   for lbl, n in counts.items()]
        preview = [{"no": int(r.no), "teks": r.teks, "prediksi": r.prediksi,
                    "keyakinan": None if pd.isna(r.keyakinan_persen) else float(r.keyakinan_persen)}
                   for r in out.head(PREVIEW_ROWS).itertuples()]
        return render_batch(
            token=token, summary=summary, preview=preview, default_model=model_key,
            info={"column": col, "total": len(out), "skipped_empty": skipped_empty,
                  "truncated": truncated, "max_rows": MAX_BATCH_ROWS, "preview_rows": PREVIEW_ROWS,
                  "model": MODEL_NAMES[model_key]})

    @app.get("/unduh/<token>")
    def unduh(token):
        if not re.fullmatch(r"[0-9a-f]{32}", token):
            return render_template("error.html", code=404, title="File tidak ditemukan",
                                   message="Tautan unduhan tidak valid."), 404
        path = batch_dir / f"{token}.csv"
        if not path.exists():
            return render_template("error.html", code=404, title="File sudah kedaluwarsa",
                                   message="Hasil prediksi hanya disimpan satu jam. Unggah ulang CSV Anda."), 404
        return send_file(path, mimetype="text/csv", as_attachment=True,
                         download_name="hasil_prediksi_sms.csv")

    # ------------------------------------------------------------ error handler
    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        msg = f"File terlalu besar. Maksimal {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        if request.path.startswith("/api/"):
            return api_error(msg, 413)
        if request.path == "/batch":
            return render_batch(413, error=msg, default_model=store.best_key)
        return render_template("error.html", code=413, title="File terlalu besar", message=msg), 413

    @app.errorhandler(HTTPException)
    def http_error(exc):
        if request.path.startswith("/api/"):
            return api_error(exc.description, exc.code)
        titles = {404: "Halaman tidak ditemukan", 405: "Metode tidak diizinkan"}
        return render_template("error.html", code=exc.code, title=titles.get(exc.code, exc.name),
                               message=exc.description), exc.code

    @app.errorhandler(Exception)
    def server_error(exc):
        log.exception("Kesalahan tak terduga: %s", exc)
        if request.path.startswith("/api/"):
            return api_error("Terjadi kesalahan di server. Coba lagi.", 500)
        return render_template("error.html", code=500, title="Terjadi kesalahan",
                               message="Server gagal memproses permintaan. Coba lagi sebentar lagi."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
