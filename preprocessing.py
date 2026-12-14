import re

URL_RE = re.compile(r"(https?://\S+|www\.\S+|\b[\w\-]+\.(?:com|co\.id|id|net|org|info|xyz|me|ly)\b\S*)", re.I)
NOMOR_PANJANG_RE = re.compile(r"\b\d{8,}\b")
ANGKA_RE = re.compile(r"\d+")
NON_ALNUM_RE = re.compile(r"[^a-z\s]")
SPASI_RE = re.compile(r"\s+")

SLANG = {
    "yg": "yang", "dgn": "dengan", "utk": "untuk", "tdk": "tidak", "gk": "tidak", "ga": "tidak",
    "gak": "tidak", "nggak": "tidak", "ngga": "tidak", "enggak": "tidak", "krn": "karena",
    "karna": "karena", "sdh": "sudah", "udh": "sudah", "udah": "sudah", "blm": "belum",
    "jgn": "jangan", "bs": "bisa", "sy": "saya", "gue": "saya", "gw": "saya", "lu": "kamu",
    "dr": "dari", "dlm": "dalam", "pd": "pada", "tgl": "tanggal", "hrs": "harus", "skrg": "sekarang",
    "trs": "terus", "trims": "terima kasih", "makasih": "terima kasih", "thx": "terima kasih",
    "bgt": "banget", "aja": "saja", "kpd": "kepada", "sbg": "sebagai", "org": "orang",
    "hub": "hubungi", "info": "informasi", "pls": "tolong", "plis": "tolong",
}

STOPWORDS = {
    "yang", "di", "ke", "dari", "dan", "atau", "ini", "itu", "dengan", "untuk", "pada", "adalah",
    "dalam", "juga", "akan", "ada", "saya", "kami", "kita", "dia", "mereka", "nya", "lah", "kah",
    "pun", "sih", "deh", "dong", "kok", "ya", "yah", "nih", "tuh", "saja", "oleh", "sebagai",
    "karena", "agar", "supaya", "jika", "bila", "sudah", "telah", "sedang", "masih", "lagi",
    "se", "si", "sang", "para", "yg", "dg",
}


def clean_text(text):
    text = str(text).lower()
    text = URL_RE.sub(" tautan ", text)
    text = NOMOR_PANJANG_RE.sub(" nomorpanjang ", text)
    text = ANGKA_RE.sub(" angka ", text)
    text = NON_ALNUM_RE.sub(" ", text)
    text = SPASI_RE.sub(" ", text).strip()
    tokens = []
    for tok in text.split():
        tok = SLANG.get(tok, tok)
        for t in tok.split():
            if t not in STOPWORDS and len(t) > 1:
                tokens.append(t)
    return " ".join(tokens)
