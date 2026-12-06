"""Elektrikli arac ve sarj soketi arastirmasi - 1. adim.
CSV dosyasini okur, 37 ayin eksiksiz oldugunu denetler.
Python 3.x standart kutuphaneleri disinda kurulum gerekmez.
"""
import csv
from pathlib import Path
from datetime import datetime

klasor = Path(__file__).resolve().parent
dosya = klasor / "elektrikli_arac_sarj_2023_2026.csv"

if not dosya.exists():
    raise FileNotFoundError(f"CSV bulunamadi: {dosya}\nIki dosyayi ayni klasore koymalisin.")

with dosya.open("r", encoding="utf-8-sig", newline="") as f:
    satirlar = list(csv.DictReader(f))

veriler = []
for satir in satirlar:
    tarih = datetime.strptime(satir["tarih"], "%Y-%m")
    arac = int(satir["elektrikli_arac"])
    soket = int(satir["sarj_soketi"])
    veriler.append((tarih, arac, soket))

assert len(veriler) == 37, "37 aylik gozlem olmali."
assert veriler[0][0].strftime("%Y-%m") == "2023-09"
assert veriler[-1][0].strftime("%Y-%m") == "2026-09"
assert all(a > 0 and s > 0 for _, a, s in veriler), "Bos veya gecersiz sayi var."
assert all(
    (sonraki[0].year - onceki[0].year) * 12
    + sonraki[0].month - onceki[0].month == 1
    for onceki, sonraki in zip(veriler, veriler[1:])
), "Aylik tarih dizisinde eksik veya tekrar eden ay var."

print("VERI SETI KONTROLU TAMAMLANDI")
print("Gozlem sayisi:", len(veriler))
print("Baslangic:", veriler[0][0].strftime("%Y-%m"))
print("Bitis:", veriler[-1][0].strftime("%Y-%m"))
print("\nIlk 3 gozlem:")
for t, a, s in veriler[:3]:
    print(t.strftime("%Y-%m"), "  arac:", a, "  soket:", s)
print("\nSon 3 gozlem:")
for t, a, s in veriler[-3:]:
    print(t.strftime("%Y-%m"), "  arac:", a, "  soket:", s)
