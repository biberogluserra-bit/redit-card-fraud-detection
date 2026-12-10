import csv
import math
import random
import time
import tkinter as tk

from collections import deque
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


# -------------------------------------------------
# ORTAM VE YOL BULMA
# -------------------------------------------------

def komsulari_bul(konum):
    """Sadece mevcut odalara, dört yönde geçiş yapılabilir."""
    komsular = []
    sutun = konum % sutun_sayisi

    if konum - sutun_sayisi >= 0:
        komsular.append((konum - sutun_sayisi, "Yukarı"))

    if konum + sutun_sayisi < len(odalar):
        komsular.append((konum + sutun_sayisi, "Aşağı"))

    if sutun > 0:
        komsular.append((konum - 1, "Sol"))

    if sutun < sutun_sayisi - 1 and konum + 1 < len(odalar):
        komsular.append((konum + 1, "Sağ"))

    return komsular


def yol_bul(baslangic):
    """
    BFS ile en yakın kirli odaya en kısa yolu bulur.
    Bütün temizlik turu için küresel minimum garantisi vermez.
    """
    kuyruk = deque([baslangic])
    onceki = {baslangic: None}

    while kuyruk:
        konum = kuyruk.popleft()

        if odalar[konum] == "kirli":
            yol = []

            while konum != baslangic:
                eski_konum, yon = onceki[konum]
                yol.append((konum, yon))
                konum = eski_konum

            yol.reverse()
            return yol

        for komsu, yon in komsulari_bul(konum):
            if komsu not in onceki:
                onceki[komsu] = (konum, yon)
                kuyruk.append(komsu)

    return []


# -------------------------------------------------
# KAYITLAR
# -------------------------------------------------

def durum_metni():
    return (
        f"Robot: Oda {robot_konumu + 1}; "
        f"Odalar: {', '.join(odalar)}"
    )


def kayit_ekle(eylem, once, sonra, aciklama):
    kayit = {
        "Adım": len(kayitlar),
        "Eylem": eylem,
        "Önce": once,
        "Sonra": sonra,
        "Açıklama": aciklama
    }
    kayitlar.append(kayit)

    log_alani.config(state="normal")
    log_alani.insert(
        "end",
        f"{kayit['Adım']:03d} | {eylem} | {aciklama}\n"
    )
    log_alani.see("end")
    log_alani.config(state="disabled")


def ozet_satirlari():
    n = len(odalar)

    return [
        "ROBOT SÜPÜRGE — HEDEF TABANLI AJAN",
        "",
        "Hedef: Bütün odaların temiz olması",
        "Yöntem: BFS ile en yakın kirli odaya yol planlama",
        "Ortam: Tam gözlemlenebilir, çalışma sırasında statik",
        "Hareketler: Yukarı, aşağı, sağ, sol",
        "Temizlik: Kirli odada otomatik işlem",
        "Yeniden kirlenme: Yok",
        "",
        f"Oda sayısı: {n}",
        f"Sütun sayısı: {sutun_sayisi}",
        f"Başlangıçta kirli oda: {baslangic_kirli}",
        f"Hareket sayısı: {hareket_sayisi}",
        f"Temizlenen oda sayısı: {temizlenen_oda_sayisi}",
        f"Kalan kirli oda: {odalar.count('kirli')}",
        f"Toplam işlem: {hareket_sayisi + temizlenen_oda_sayisi}",
        f"BFS hesaplama süresi: {planlama_suresi:.6f} saniye",
        f"Hedef tamamlandı: {'Evet' if 'kirli' not in odalar else 'Hayır'}",
        "",
        f"Yönergedeki hesap (4 × n × 2): {4 * n * 2}",
        f"Tam ortam durum uzayı (n × 2^n): {n * (2 ** n)}",
        "",
        "Açıklama: Yönergedeki hesap hareket sayısını içerir.",
        "Standart tam durum tanımı robot konumu ve tüm odaların",
        "temiz/kirli vektöründen oluştuğunda n × 2^n elde edilir.",
        "Bu iki sayı tek koşuda ziyaret edilen durum sayısı değildir.",
        "",
        "BFS her hedefe en kısa yolu bulur; bütün tur için",
        "minimum toplam hareket garantisi vermez.",
        "Hesaplama süresi animasyon beklemelerini içermez.",
        "",
        "İŞLEM KAYITLARI",
        ""
    ]


def dosyaya_yaz(dosya_yolu):
    dosya_yolu = Path(dosya_yolu)

    if dosya_yolu.suffix.lower() == ".csv":
        with dosya_yolu.open(
            "w", encoding="utf-8-sig", newline=""
        ) as dosya:
            yazici = csv.DictWriter(
                dosya,
                fieldnames=[
                    "Adım", "Eylem", "Önce", "Sonra", "Açıklama"
                ]
            )
            yazici.writeheader()
            yazici.writerows(kayitlar)
    else:
        with dosya_yolu.open("w", encoding="utf-8") as dosya:
            dosya.write("\n".join(ozet_satirlari()) + "\n")

            for kayit in kayitlar:
                dosya.write(
                    f"{kayit['Adım']:03d} | "
                    f"{kayit['Eylem']} | "
                    f"{kayit['Açıklama']}\n"
                    f"  Önce: {kayit['Önce']}\n"
                    f"  Sonra: {kayit['Sonra']}\n\n"
                )


def kayitlari_kaydet():
    if not odalar:
        return

    dosya_yolu = filedialog.asksaveasfilename(
        title="Kayıtları kaydet",
        initialfile="robot_kayitlari.txt",
        defaultextension=".txt",
        filetypes=[
            ("Özet ve kayıtlar", "*.txt"),
            ("İşlem tablosu", "*.csv")
        ]
    )

    if not dosya_yolu:
        return

    try:
        dosyaya_yaz(dosya_yolu)
        messagebox.showinfo("Kaydedildi", str(dosya_yolu))
    except OSError as hata:
        messagebox.showerror("Kayıt hatası", str(hata))


# -------------------------------------------------
# EKRAN
# -------------------------------------------------

def ekrani_guncelle():
    for i, kutu in enumerate(oda_kutulari):
        temiz = odalar[i] == "temiz"
        renk = "#C8EFD5" if temiz else "#FFD296"
        yazi = f"Oda {i + 1}\n{odalar[i]}"

        if i == robot_konumu:
            yazi += "\nROBOT"
            yazi_rengi = "#153D74"
        else:
            yazi_rengi = "#222222"

        kutu.config(
            text=yazi,
            bg=renk,
            fg=yazi_rengi,
            relief="sunken" if i == robot_konumu else "solid"
        )

    sayac_var.set(
        f"Hareket: {hareket_sayisi}   |   "
        f"Temizlenen: {temizlenen_oda_sayisi}   |   "
        f"Kalan kirli: {odalar.count('kirli')}"
    )

    baslat_dugmesi.config(
        state="normal"
        if odalar and not calisiyor and not tamamlandi
        else "disabled"
    )
    adim_dugmesi.config(
        state="normal"
        if odalar and not calisiyor and not tamamlandi
        else "disabled"
    )
    duraklat_dugmesi.config(
        state="normal" if calisiyor else "disabled"
    )


def kutulari_olustur():
    for kutu in oda_kutulari:
        kutu.destroy()

    oda_kutulari.clear()

    for i in range(len(odalar)):
        kutu = tk.Label(
            oda_alani,
            width=12,
            height=4,
            font=("Arial", 11),
            borderwidth=2
        )
        kutu.grid(
            row=i // sutun_sayisi,
            column=i % sutun_sayisi,
            padx=5,
            pady=5
        )
        oda_kutulari.append(kutu)

    tuval.xview_moveto(0)
    tuval.yview_moveto(0)


# -------------------------------------------------
# SİMÜLASYON KONTROLÜ
# -------------------------------------------------

def duraklat():
    global calisiyor, zamanlayici

    calisiyor = False

    if zamanlayici is not None:
        pencere.after_cancel(zamanlayici)
        zamanlayici = None

    if odalar and not tamamlandi:
        durum_var.set("Duraklatıldı. Başlat ile devam edebilirsin.")

    ekrani_guncelle()


def yeni_ortam():
    global odalar, sutun_sayisi, robot_konumu
    global hareket_sayisi, temizlenen_oda_sayisi
    global baslangic_kirli, planlama_suresi, tamamlandi

    try:
        n = int(oda_sayisi_var.get())

        # Görsel arayüz kapasitesi; oda sayısı yine kullanıcı girdisidir.
        if not 1 <= n <= 200:
            raise ValueError

    except ValueError:
        messagebox.showerror(
            "Geçersiz oda sayısı",
            "1 ile 200 arasında bir tam sayı gir."
        )
        return

    if odalar and not tamamlandi and (
        hareket_sayisi or temizlenen_oda_sayisi
    ):
        devam = messagebox.askyesno(
            "Yeni ortam",
            "Mevcut koşu sıfırlanacak. Devam edilsin mi?"
        )
        if not devam:
            return

    duraklat()

    tur = baslangic_turu_var.get()

    if tur == "Hepsi kirli":
        odalar = ["kirli"] * n
    elif tur == "Hepsi temiz":
        odalar = ["temiz"] * n
    else:
        odalar = [
            random.choice(["kirli", "temiz"])
            for _ in range(n)
        ]

    sutun_sayisi = math.ceil(math.sqrt(n))
    robot_konumu = 0
    hareket_sayisi = 0
    temizlenen_oda_sayisi = 0
    baslangic_kirli = odalar.count("kirli")
    planlama_suresi = 0.0
    tamamlandi = False

    kayitlar.clear()
    log_alani.config(state="normal")
    log_alani.delete("1.0", "end")
    log_alani.config(state="disabled")

    kutulari_olustur()

    kayit_ekle(
        "Başlangıç",
        "-",
        durum_metni(),
        f"{n} oda oluşturuldu. Robot 1. odada."
    )

    bilgi_var.set(
        f"Hedef tabanlı ajan · BFS · "
        f"Yönerge hesabı: 4 × {n} × 2 = {8 * n}"
    )
    durum_var.set("Hazır. Başlat veya Tek adım düğmesini kullan.")
    ekrani_guncelle()


def bitir(basarili):
    global tamamlandi, calisiyor

    if tamamlandi:
        return

    tamamlandi = True
    calisiyor = False

    mesaj = (
        "Bütün odalar temiz. Hedef tamamlandı."
        if basarili
        else "Yol bulunamadı. Kirli odalar kaldı."
    )

    kayit_ekle(
        "Bitiş",
        durum_metni(),
        durum_metni(),
        mesaj
    )
    durum_var.set(mesaj)
    ekrani_guncelle()

    # Önceki otomatik kayıt dosyasının üzerine yazar.
    dosya_yolu = (
        Path(__file__).resolve().parent / "robot_kayitlari.txt"
    )

    try:
        dosyaya_yaz(dosya_yolu)
        durum_var.set(
            mesaj + " Kayıtlar robot_kayitlari.txt dosyasına yazıldı."
        )
    except OSError:
        messagebox.showwarning(
            "Otomatik kayıt yapılamadı",
            "Kayıtları kaydet düğmesiyle başka bir klasör seç."
        )


def bir_islem_yap():
    global robot_konumu, hareket_sayisi
    global temizlenen_oda_sayisi, planlama_suresi

    if tamamlandi:
        return

    if "kirli" not in odalar:
        bitir(True)
        return

    once = durum_metni()

    # Her adımda ya otomatik temizlik ya da bir hareket yapılır.
    if odalar[robot_konumu] == "kirli":
        odalar[robot_konumu] = "temiz"
        temizlenen_oda_sayisi += 1

        mesaj = f"Oda {robot_konumu + 1}: kirli → temiz"
        kayit_ekle(
            "Otomatik temizlik",
            once,
            durum_metni(),
            mesaj
        )

    else:
        baslangic_zamani = time.perf_counter()
        yol = yol_bul(robot_konumu)
        planlama_suresi += time.perf_counter() - baslangic_zamani

        if not yol:
            bitir(False)
            return

        hedef = yol[-1][0] + 1
        yeni_konum, yon = yol[0]
        eski_oda = robot_konumu + 1

        robot_konumu = yeni_konum
        hareket_sayisi += 1

        mesaj = (
            f"Oda {eski_oda} → Oda {robot_konumu + 1}. "
            f"Yön: {yon}. Hedef: Oda {hedef}."
        )
        kayit_ekle(yon, once, durum_metni(), mesaj)

    durum_var.set(mesaj)
    ekrani_guncelle()

    if "kirli" not in odalar:
        bitir(True)


def otomatik_adim():
    global zamanlayici

    zamanlayici = None

    if not calisiyor:
        return

    bir_islem_yap()

    if calisiyor and not tamamlandi:
        zamanlayici = pencere.after(
            hiz_var.get(),
            otomatik_adim
        )


def baslat():
    global calisiyor

    if not odalar or calisiyor or tamamlandi:
        return

    calisiyor = True
    ekrani_guncelle()
    otomatik_adim()


def tek_adim():
    if odalar and not calisiyor and not tamamlandi:
        bir_islem_yap()


def kapat():
    duraklat()
    pencere.destroy()


# -------------------------------------------------
# BAŞLANGIÇ DEĞİŞKENLERİ
# -------------------------------------------------

odalar = []
oda_kutulari = []
kayitlar = []

sutun_sayisi = 1
robot_konumu = 0
hareket_sayisi = 0
temizlenen_oda_sayisi = 0
baslangic_kirli = 0
planlama_suresi = 0.0

calisiyor = False
tamamlandi = False
zamanlayici = None


# -------------------------------------------------
# GÖRSEL ARAYÜZ
# -------------------------------------------------

pencere = tk.Tk()
pencere.title("Robot Süpürge — Hedef Tabanlı Ajan")
pencere.geometry("1000x780")
pencere.minsize(880, 650)

ana_alan = ttk.Frame(pencere, padding=15)
ana_alan.pack(fill="both", expand=True)

ttk.Label(
    ana_alan,
    text="Robot Süpürge Simülasyonu",
    font=("Arial", 21, "bold")
).pack(anchor="w", pady=(0, 10))

bilgi_var = tk.StringVar()
ttk.Label(
    ana_alan,
    textvariable=bilgi_var
).pack(anchor="w", pady=(0, 12))


# Ortam ayarları
ayarlar = ttk.Frame(ana_alan)
ayarlar.pack(fill="x")

oda_sayisi_var = tk.StringVar(value="0")
baslangic_turu_var = tk.StringVar(value="Rastgele")

ttk.Label(
    ayarlar,
    text="Oda sayısı (1–200):"
).pack(side="left")

ttk.Entry(
    ayarlar,
    textvariable=oda_sayisi_var,
    width=7
).pack(side="left", padx=8)

ttk.Combobox(
    ayarlar,
    textvariable=baslangic_turu_var,
    values=("Rastgele", "Hepsi kirli", "Hepsi temiz"),
    state="readonly",
    width=15
).pack(side="left", padx=8)

ttk.Button(
    ayarlar,
    text="Yeni ortam oluştur",
    command=yeni_ortam
).pack(side="left", padx=8)


# Kontrol düğmeleri
kontroller = ttk.Frame(ana_alan)
kontroller.pack(fill="x", pady=12)

baslat_dugmesi = ttk.Button(
    kontroller,
    text="Başlat / Devam",
    command=baslat
)
baslat_dugmesi.pack(side="left", padx=(0, 6))

duraklat_dugmesi = ttk.Button(
    kontroller,
    text="Duraklat",
    command=duraklat
)
duraklat_dugmesi.pack(side="left", padx=6)

adim_dugmesi = ttk.Button(
    kontroller,
    text="Tek adım",
    command=tek_adim
)
adim_dugmesi.pack(side="left", padx=6)

ttk.Button(
    kontroller,
    text="Kayıtları kaydet",
    command=kayitlari_kaydet
).pack(side="left", padx=6)

ttk.Label(
    kontroller,
    text="Adım aralığı (ms):"
).pack(side="left", padx=(15, 4))

hiz_var = tk.IntVar(value=700)

tk.Scale(
    kontroller,
    from_=100,
    to=1500,
    resolution=100,
    orient="horizontal",
    variable=hiz_var,
    length=150
).pack(side="left")


# Sayaçlar ve durum
sayac_var = tk.StringVar()
durum_var = tk.StringVar()

ttk.Label(
    ana_alan,
    textvariable=sayac_var,
    font=("Arial", 12, "bold")
).pack(anchor="w", pady=5)

ttk.Label(
    ana_alan,
    textvariable=durum_var,
    wraplength=850
).pack(anchor="w", pady=5)

ttk.Label(
    ana_alan,
    text="Yeşil: temiz  |  Turuncu: kirli  |  ROBOT: mevcut konum"
).pack(anchor="w", pady=5)


# Kaydırılabilir oda alanı
cerceve = ttk.Frame(ana_alan)
cerceve.pack(fill="both", expand=True, pady=10)

tuval = tk.Canvas(
    cerceve,
    bg="white",
    highlightthickness=0,
    height=300
)

dikey_kaydirma = ttk.Scrollbar(
    cerceve,
    orient="vertical",
    command=tuval.yview
)

yatay_kaydirma = ttk.Scrollbar(
    cerceve,
    orient="horizontal",
    command=tuval.xview
)

tuval.configure(
    yscrollcommand=dikey_kaydirma.set,
    xscrollcommand=yatay_kaydirma.set
)

cerceve.rowconfigure(0, weight=1)
cerceve.columnconfigure(0, weight=1)

tuval.grid(row=0, column=0, sticky="nsew")
dikey_kaydirma.grid(row=0, column=1, sticky="ns")
yatay_kaydirma.grid(row=1, column=0, sticky="ew")

oda_alani = tk.Frame(tuval, bg="white")
tuval.create_window((0, 0), window=oda_alani, anchor="nw")


def kaydirma_alanini_guncelle(event):
    tuval.configure(scrollregion=tuval.bbox("all"))


oda_alani.bind("<Configure>", kaydirma_alanini_guncelle)


# Ekrandaki işlem günlüğü
ttk.Label(
    ana_alan,
    text="İşlem günlüğü",
    font=("Arial", 11, "bold")
).pack(anchor="w")

log_cerceve = ttk.Frame(ana_alan)
log_cerceve.pack(fill="x", pady=5)

log_alani = tk.Text(
    log_cerceve,
    height=7,
    wrap="word",
    font=("Consolas", 10),
    state="disabled"
)

log_kaydirma = ttk.Scrollbar(
    log_cerceve,
    orient="vertical",
    command=log_alani.yview
)

log_alani.configure(yscrollcommand=log_kaydirma.set)
log_kaydirma.pack(side="right", fill="y")
log_alani.pack(side="left", fill="both", expand=True)

pencere.protocol("WM_DELETE_WINDOW", kapat)

durum_var.set("Oda sayısını girip Yeni ortam oluştur düğmesine bas.")
ekrani_guncelle()
pencere.mainloop()
