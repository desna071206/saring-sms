(function () {
  "use strict";

  var form = document.getElementById("form-periksa");
  if (!form) return;

  var teks = document.getElementById("teks");
  var hitung = document.getElementById("hitung");
  var tombol = document.getElementById("tombol");
  var galat = document.getElementById("galat");
  var hasil = document.getElementById("hasil");
  var MAKS = parseInt(teks.getAttribute("maxlength"), 10) || 1000;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function kelasWarna(label) {
    return "k-" + String(label).toLowerCase().replace(/[^a-z0-9]+/g, "-");
  }
  function persen(p) {
    var v = p * 100;
    if (v > 0 && v < 1) return "<1%";
    return Math.round(v) + "%";
  }
  function tampilkanGalat(pesan) {
    galat.textContent = pesan;
    galat.hidden = !pesan;
  }

  function perbaruiHitung() {
    hitung.textContent = teks.value.length + " / " + MAKS + " karakter";
  }
  teks.addEventListener("input", function () { perbaruiHitung(); tampilkanGalat(""); });
  teks.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") form.requestSubmit();
  });

  document.querySelectorAll("[data-contoh]").forEach(function (b) {
    b.addEventListener("click", function () {
      teks.value = b.getAttribute("data-contoh");
      perbaruiHitung();
      tampilkanGalat("");
      teks.focus();
    });
  });

  function bangunBar(probs, classes) {
    var bar = el("div", "bar");
    bar.setAttribute("role", "img");
    bar.setAttribute("aria-label", classes.map(function (c) { return c + " " + persen(probs[c] || 0); }).join(", "));
    classes.forEach(function (c) {
      var s = el("span", "seg " + kelasWarna(c));
      s.style.width = ((probs[c] || 0) * 100) + "%";
      bar.appendChild(s);
    });
    var legenda = el("ul", "legenda");
    classes.forEach(function (c) {
      var li = el("li", kelasWarna(c));
      li.appendChild(el("i"));
      li.appendChild(document.createTextNode(c + " " + persen(probs[c] || 0)));
      legenda.appendChild(li);
    });
    var wadah = document.createDocumentFragment();
    wadah.appendChild(bar);
    wadah.appendChild(legenda);
    return wadah;
  }

  function render(d) {
    hasil.textContent = "";
    var v = d.verdict;
    var kv = kelasWarna(v.label);

    var vonis = el("div", "vonis " + kv);
    vonis.appendChild(el("span", "stempel", v.label));
    var ket = v.total > 1
      ? v.agree + " dari " + v.total + " model sepakat, rata-rata keyakinan " + persen(v.confidence) + "."
      : "Keyakinan model " + persen(v.confidence) + ".";
    vonis.appendChild(el("p", "vonis-ket", ket));
    hasil.appendChild(vonis);

    if (v.low_confidence) {
      hasil.appendChild(el("p", "peringatan",
        "Keyakinan rendah. Model kurang yakin dengan SMS ini, jadi periksa sendiri sebelum bertindak."));
    }

    var pesan = el("div", "pesan " + kv);
    var gel = el("p", "gelembung");
    if (d.explain && d.explain.segments) {
      d.explain.segments.forEach(function (s) {
        if (s.hot) gel.appendChild(el("mark", "kunci", s.t));
        else gel.appendChild(document.createTextNode(s.t));
      });
    } else {
      gel.textContent = d.text;
    }
    pesan.appendChild(gel);
    if (d.explain && d.explain.terms && d.explain.terms.length) {
      pesan.appendChild(el("p", "keterangan",
        "Kata yang paling mendorong ke \"" + d.explain.label + "\" menurut " + d.explain.model + ": " +
        d.explain.terms.join(", ") + "."));
    }
    hasil.appendChild(pesan);

    hasil.appendChild(el("h2", null, d.models.length > 1 ? "Perbandingan model" : "Hasil model"));
    var daftar = el("ul", "daftar-model");
    d.models.forEach(function (m) {
      var li = el("li", kelasWarna(m.label));
      var atas = el("div", "model-atas");
      atas.appendChild(el("span", "model-nama", m.name));
      atas.appendChild(el("span", "chip-label", m.label + " " + persen(m.confidence)));
      li.appendChild(atas);
      li.appendChild(bangunBar(m.probs, d.classes));
      daftar.appendChild(li);
    });
    hasil.appendChild(daftar);
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var isi = teks.value.trim();
    if (!isi) { tampilkanGalat("Isi SMS tidak boleh kosong. Tempel atau ketik SMS dulu."); teks.focus(); return; }

    var model = form.querySelector('input[name="model"]:checked').value;
    tampilkanGalat("");
    tombol.disabled = true;
    tombol.textContent = "Memeriksa...";

    fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: isi, model: model })
    })
      .then(function (r) {
        return r.json().then(function (d) { return { ok: r.ok, d: d }; });
      })
      .then(function (res) {
        if (!res.ok || !res.d.ok) { tampilkanGalat(res.d.error || "Gagal memeriksa SMS."); return; }
        render(res.d);
      })
      .catch(function () {
        tampilkanGalat("Tidak bisa menghubungi server. Periksa koneksi internet lalu coba lagi.");
      })
      .then(function () {
        tombol.disabled = false;
        tombol.textContent = "Periksa SMS";
      });
  });

  perbaruiHitung();
})();
