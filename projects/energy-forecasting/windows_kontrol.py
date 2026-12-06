"""Paketi baştan çalıştırıp teslim edilen sonuçlarla karşılaştırır.

Kullanım (paket klasöründe, sanal ortam etkinken):
    python windows_kontrol.py

Yaptıkları:
  1. Python, NumPy, statsmodels, matplotlib ve Node.js sürümlerini kontrol eder.
  2. Teslim edilen sonuclar/ klasörünü sonuclar_teslim/ adıyla yedekler (bir kez).
  3. deneyi_calistir.py, dogrulama.py, istatistik_analizi.py ve takvim_deneyi.py betiklerini sırayla çalıştırır.
  4. Yeni CSV dosyalarını yedektekilerle sayısal olarak karşılaştırır (süre sütunu hariç).
  5. HTML arayüzündeki test tablosunun ozet.csv ile aynı olduğunu ve beş şeklin üretildiğini kontrol eder.
  6. Sonucu ekrana ve kontrol_raporu.txt dosyasına yazar.
"""
import csv
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sonuclar"
BACKUP = ROOT / "sonuclar_teslim"
SCRIPTS = ["deneyi_calistir.py", "dogrulama.py", "istatistik_analizi.py", "takvim_deneyi.py"]
TOLERANCE = 1e-6  # kWh cinsinden izin verilen en büyük mutlak fark
lines = []


def log(text=""):
    print(text, flush=True)
    lines.append(text)


def versions():
    log(f"İşletim sistemi : {platform.platform()}")
    log(f"Python          : {platform.python_version()} ({sys.executable})")
    ok = True
    for module in ("numpy", "scipy", "statsmodels", "matplotlib"):
        try:
            log(f"{module:<16}: {__import__(module).__version__}")
        except ImportError:
            log(f"{module:<16}: YÜKLÜ DEĞİL  ->  python -m pip install -r requirements.txt")
            ok = False
    try:
        node = subprocess.run(["node", "--version"], capture_output=True, text=True, check=True).stdout.strip()
        log(f"Node.js         : {node}")
    except (OSError, subprocess.CalledProcessError):
        log("Node.js         : BULUNAMADI  ->  https://nodejs.org adresinden LTS sürümünü kurun")
        ok = False
    if sys.version_info[:2] != (3, 12):
        log("UYARI: README Python 3.12 diyor; farklı sürümde küçük sayısal farklar olabilir.")
    return ok


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))


def compare(name):
    old, new = read_csv(BACKUP / name), read_csv(OUT / name)
    if old[0] != new[0] or len(old) != len(new):
        return False, f"{name}: sütunlar veya satır sayısı farklı"
    skip = {i for i, h in enumerate(old[0]) if h == "egitim_ve_tahmin_sn"}
    worst = 0.0
    for a_row, b_row in zip(old[1:], new[1:]):
        for i, (a, b) in enumerate(zip(a_row, b_row)):
            if i in skip:
                continue
            try:
                worst = max(worst, abs(float(a) - float(b)))
            except ValueError:
                if a != b:
                    return False, f"{name}: metin farkı ({a!r} / {b!r})"
    return worst <= TOLERANCE, f"{name}: en büyük fark {worst:.2e}"


def check_html():
    html = (ROOT / "ABR_Enerji_Tahmini.html").read_text(encoding="utf8")
    body = re.search(r"<h2>Nihai test sonuçları</h2>.*?<tbody>(.*?)</tbody>", html, re.S)
    if not body:
        return False, "HTML: test tablosu bulunamadı"
    shown = {cells[0]: cells[1] for cells in
             (re.findall(r"<td>(.*?)</td>", row) for row in re.findall(r"<tr>(.*?)</tr>", body[1]))}
    names = {"AR24": "AR(24)", "Base": "Önceki saat", "LSTM": "LSTM",
             "Boost": "Gradyan artırmalı ağaçlar", "RF": "Random Forest"}
    expected = {names[r[0]]: format(float(r[3]), ".2f").replace(".", ",")
                for r in read_csv(OUT / "ozet.csv")[1:] if r[1] == "test"}
    return shown == expected, f"HTML test tablosu ozet.csv ile {'aynı' if shown == expected else 'FARKLI'}"


def main():
    log("=== Ortam ===")
    if not versions():
        log("\nEksik bileşen var; kurup tekrar çalıştırın.")
        return 1
    if not BACKUP.exists():
        shutil.copytree(OUT, BACKUP)
        log(f"\nTeslim edilen sonuçlar yedeklendi: {BACKUP.name}")
    else:
        log(f"\nVar olan yedek kullanılıyor: {BACKUP.name}")

    log("\n=== Betikler ===")
    for script in SCRIPTS:
        start = time.perf_counter()
        result = subprocess.run([sys.executable, str(ROOT / script)], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8", errors="replace",
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        seconds = time.perf_counter() - start
        status = "TAMAM" if result.returncode == 0 else "HATA"
        log(f"{script:<24} {status}  ({seconds:.1f} sn)")
        if result.returncode != 0:
            log(result.stderr[-3000:])
            log("Bir betik hata verdi; kontrol durduruldu.")
            return 1

    log("\n=== Sonuç karşılaştırması (teslim edilen ve yeni) ===")
    all_ok = True
    for path in sorted(BACKUP.glob("*.csv")):
        ok, message = compare(path.name)
        all_ok &= ok
        log(("TAMAM  " if ok else "FARK   ") + message)
    ok, message = check_html()
    all_ok &= ok
    log(("TAMAM  " if ok else "FARK   ") + message)
    figures = sorted(p.name for p in (ROOT / "sekiller").glob("sekil_*.png"))
    fig_ok = len(figures) == 5
    all_ok &= fig_ok
    log(("TAMAM  " if fig_ok else "FARK   ") + f"Şekil sayısı: {len(figures)}/5")

    log("\n=== SONUÇ: " + ("BÜTÜN KONTROLLER GEÇTİ" if all_ok else "FARK VAR, yukarıdaki satırlara bakın") + " ===")
    (ROOT / "kontrol_raporu.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Rapor: kontrol_raporu.txt")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
