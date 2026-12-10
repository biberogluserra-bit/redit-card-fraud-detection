"""PACMAN - FINAL | Insan ve Utility-Based Rational Agent

Calistirma: IDLE > File > Open > Pacman_Final.py > F5.
Sadece Python standart kutuphaneleri kullanilir (tkinter dahil).

Oynanis:
  - INSAN ONCE veya AI ONCE secilir.
  - Insan yon tuslariyla oynar, AI kendisi karar verir.
  - Ilk tur bitince DIGER TURA GEC'e basilir.
  - Iki oyuncu ayni senaryoda baslar: ayni harita, hayalet
    baslangiclari, yiyecekler, enerji toplari ve rastgelelik tohumu.
  - YENI SENARYO farkli hayalet yerlestirir; AI bu degisime tepki verir.
  - AYNI SENARYO ile ayni kosullar yeniden oynanabilir.
  - Son ekranda kazanan: tamamlama > puan > kisa sure.

Yapay zeka karar mekanizmasi UtilityBasedAgent.hareket_sec() icindedir.
"""

from collections import deque, Counter
import random
import time
import tkinter as tk

# --------- SABIT OYUN KURALLARI: INSAN VE AI ICIN AYNI ---------
KARE = 32  # Izin verilen en buyuk kare; ekran boyutuna gore kucultulur.
YEMEK_PUANI = 10
ENERJI_PUANI = 50
HAYALET_PUANI = 100
HAREKET_BEDELI = -1
ENERJI_SURESI = 12  # Topun alindigi hamle + sonraki 12 gecerli hamle.
HAYALET_HAREKET_ARALIGI = 3
RASTGELELIK_TOHUMU = 2026  # Fallback; gercek karsilastirmada yeni tohum secilir.
AI_HIZI_MS = 150              # Yalnizca gorsel oynatis hizi; oyun puanini etkilemez.

HARITA = [
    "###############",
    "#P............#",
    "#.###.###.###.#",
    "#...#...#...#.#",
    "###.#.#.#.#.#.#",
    "#...#.#...#...#",
    "#.###.#####.###",
    "#.............#",
    "###.#####.###.#",
    "#...#...#...#.#",
    "#.#.#.#.#.#.#.#",
    "#.#...#...#...#",
    "#.###.###.###.#",
    "#.............#",
    "###############",
]
ENERJI_KONUMLARI = {(1, 7), (7, 7), (13, 11)}
HAYALET_BASLANGICLARI = [(7, 13), (13, 7)]
# Farkli karsilastirmalarda farkli risk duzenleri kullanilir.
# AYNI karsilastirmadaki insan ve AI kesinlikle AYNI senaryoyu oynar.
# Senaryolarin haritasi, duvarlari, yemek ve enerji toplari DEGISEMEZ.
SENARYOLAR = [
    ("KLASIK", ((7, 13), (13, 7))),
    ("YAKIN HAYALET", ((1, 9), (9, 1))),
    ("UST KORIDOR", ((7, 9), (1, 13))),
]
YONLER = {
    "Up": (-1, 0, 125),
    "Down": (1, 0, 305),
    "Left": (0, -1, 215),
    "Right": (0, 1, 35),
}
YON_ADLARI = {"Up": "YUKARI", "Down": "ASAGI", "Left": "SOL", "Right": "SAG"}


def gecerli_konum(pos):
    r, c = pos
    return 0 <= r < len(HARITA) and 0 <= c < len(HARITA[0]) and HARITA[r][c] != "#"


def komsular(pos):
    r, c = pos
    return [(r + dr, c + dc) for dr, dc, _ in YONLER.values()
            if gecerli_konum((r + dr, c + dc))]


def bfs_mesafeleri(baslangic):
    """Gercek duvarli haritada her erisilebilir kareye en kisa adim sayisi."""
    kuyruk = deque([baslangic])
    uzaklik = {baslangic: 0}
    while kuyruk:
        p = kuyruk.popleft()
        for k in komsular(p):
            if k not in uzaklik:
                uzaklik[k] = uzaklik[p] + 1
                kuyruk.append(k)
    return uzaklik


def bfs_ilk_adim(baslangic, hedef):
    """Kirmizi hayalet icin en kisa yolun ilk karesi (BFS)."""
    if baslangic == hedef:
        return baslangic
    kuyruk = deque([baslangic])
    onceki = {baslangic: None}
    while kuyruk:
        p = kuyruk.popleft()
        if p == hedef:
            break
        for k in komsular(p):
            if k not in onceki:
                onceki[k] = p
                kuyruk.append(k)
    if hedef not in onceki:
        return baslangic
    p = hedef
    while onceki[p] != baslangic:
        p = onceki[p]
    return p


def haritayi_dogrula():
    if len(HARITA) != 15 or any(len(s) != 15 for s in HARITA):
        raise ValueError("Harita 15 x 15 olmali")
    baslangiclar = [(r, c) for r, satir in enumerate(HARITA)
                    for c, x in enumerate(satir) if x == "P"]
    if len(baslangiclar) != 1:
        raise ValueError("Bir adet P baslangic konumu olmali")
    yiyecekler = {(r, c) for r, satir in enumerate(HARITA)
                  for c, x in enumerate(satir) if x == "."}
    if not ENERJI_KONUMLARI.issubset(yiyecekler):
        raise ValueError("Enerji toplari yemek karelerinde olmali")
    if not all(gecerli_konum(p) for p in HAYALET_BASLANGICLARI):
        raise ValueError("Hayalet konumu gecersiz")
    if not yiyecekler.issubset(bfs_mesafeleri(baslangiclar[0])):
        raise ValueError("Bazi yemekler erisilemez")
    return baslangiclar[0], yiyecekler - ENERJI_KONUMLARI


class OyunMantigi:
    """Insan ve AI'nin kullandigi AYNI oyun motoru."""

    def __init__(self):
        self.ilk_pacman, self.ilk_yemekler = haritayi_dogrula()
        self.hayalet_baslangiclari = tuple(HAYALET_BASLANGICLARI)
        self.rastgelelik_tohumu = RASTGELELIK_TOHUMU
        self.sifirla()

    def sifirla(self):
        self.pacman = self.ilk_pacman
        self.yemekler = set(self.ilk_yemekler)
        self.enerjiler = set(ENERJI_KONUMLARI)
        self.hayaletler = [
            {"ad": "Kirmizi", "konum": self.hayalet_baslangiclari[0],
             "baslangic": self.hayalet_baslangiclari[0], "bekleme": 0},
            {"ad": "Mavi", "konum": self.hayalet_baslangiclari[1],
             "baslangic": self.hayalet_baslangiclari[1], "bekleme": 0},
        ]
        # Ayni iki turda ayni tohum: rasgele hayalet kurali adil ve tekrar edilebilir.
        self.rng = random.Random(self.rastgelelik_tohumu)
        self.puan = 0
        self.hamle = 0
        self.guc = 0
        self.yuz_acisi = 35
        self.baslangic_zamani = None
        self.bitis_suresi = None
        self.bitti = False
        self.kazandi = False
        self.mesaj = "YON TUSLARI ile hareket et"

    def gecen_sure(self):
        if self.baslangic_zamani is None:
            return 0.0
        if self.bitis_suresi is not None:
            return self.bitis_suresi
        return time.monotonic() - self.baslangic_zamani

    def bitir(self, kazandi):
        self.bitti = True
        self.kazandi = kazandi
        self.bitis_suresi = self.gecen_sure()
        self.mesaj = ("TUM YIYECEKLER TOPLANDI!" if kazandi
                      else "OYUN BITTI: HAYALETE YAKALANDIN!")

    def carpismalari_kontrol_et(self):
        for h in self.hayaletler:
            if h["bekleme"] or h["konum"] != self.pacman:
                continue
            if self.guc > 0:
                self.puan += HAYALET_PUANI
                h["bekleme"] = 4  # Gecici kaybolur, sonra dogar.
                self.mesaj = "+100! HAYALET YAKALANDI"
            else:
                self.bitir(False)
                return

    def hayaletleri_ilerlet(self):
        for i, h in enumerate(self.hayaletler):
            if h["bekleme"]:
                h["bekleme"] -= 1
                if h["bekleme"] == 0:
                    if self.pacman == h["baslangic"]:
                        h["bekleme"] = 1
                    else:
                        h["konum"] = h["baslangic"]
                continue
            if self.hamle % HAYALET_HAREKET_ARALIGI:
                continue
            if i == 0:
                h["konum"] = bfs_ilk_adim(h["konum"], self.pacman)
            else:
                h["konum"] = self.rng.choice(komsular(h["konum"]))

    def hareket_yap(self, yon):
        """Sadece gecerli adimi uygular. Basarisiz hareket zaman/puan tuketmez."""
        if self.bitti or yon not in YONLER:
            return False
        dr, dc, aci = YONLER[yon]
        hedef = (self.pacman[0] + dr, self.pacman[1] + dc)
        if not gecerli_konum(hedef):
            return False
        if self.baslangic_zamani is None:
            self.baslangic_zamani = time.monotonic()
        self.pacman = hedef
        self.yuz_acisi = aci
        self.hamle += 1
        self.puan += HAREKET_BEDELI
        self.mesaj = "OYNAMAYA DEVAM"
        if hedef in self.yemekler:
            self.yemekler.remove(hedef)
            self.puan += YEMEK_PUANI
        yeni_enerji = hedef in self.enerjiler
        if yeni_enerji:
            self.enerjiler.remove(hedef)
            self.puan += ENERJI_PUANI
            self.guc = ENERJI_SURESI
            self.mesaj = "ENERJI AKTIF! HAYALETLERI YAKALAYABILIRSIN"

        self.carpismalari_kontrol_et()
        if not self.bitti:
            self.hayaletleri_ilerlet()
            self.carpismalari_kontrol_et()
        if not self.bitti:
            if not self.yemekler and not self.enerjiler:
                self.bitir(True)
            elif self.guc > 0 and not yeni_enerji:
                self.guc -= 1
                if self.guc == 0:
                    self.mesaj = "ENERJI SONA ERDI - HAYALETLERDEN UZAK DUR"
        return True


class UtilityBasedAgent:
    """Her gecerli hareketin beklenen faydasini puanlar, en buyugunu secer.

    UTILITY (fayda) bileşenleri ve agirliklari:
      + 24 * anlik normal yemek toplama (hedefe ulasma)
      + 75 * anlik enerji topu toplama (puan ve guvenlik)
      + 120 * gucluyken ayni karede hayalet yakalama
      + 35/(1 + d_yemek): BFS ile en yakin yemege yaklasma
      + 95/(1 + d_enerji): gucsuzken enerji topuna yaklasma
        (gucluyken katsayi 35; hedefteki enerji aninda hesaba katilir)
      + 14/(1 + d_hayalet): gucluyken hayalet yakalama sansi
      - 250: kesin olum riski (hayaletin o karede olmasi / kirmizinin gelmesi)
      - 160*p: mavi hayaletin bir sonraki hamlede o kareye gelme olasiligi
      - 58/(d_hayalet+0.35)^2: hayalete yakinlik tehlikesi (gucsuzken)
      - 3 * gecmis ziyaret sayisi (bos yere donup durmayi azaltir)
      - 1: her gecerli harekette odullendirilmeyen hareket maliyeti

    Mesafeler Manhattan degil; duvarlari dikkate alan BFS mesafesidir.
    Agirliklar sezgisel baslangic degerleridir; oyun testleriyle iyilestirilebilir.
    Bu bir ogrenme algoritmasi degildir: bir utility-based karar ajanidir.
    """

    def __init__(self):
        self.ziyaret = Counter()
        self.son_faydalar = {}

    def sifirla(self):
        self.ziyaret.clear()
        self.son_faydalar.clear()

    def hareket_sec(self, oyun):
        p = oyun.pacman
        self.ziyaret[p] += 1
        # Hayaletleri mevcut durumdan gozlemle. Rastgele hayaletin hangi
        # yone gidecegini "bilmek" yerine olasilikla riskini tahmin et.
        canli = [(i, h) for i, h in enumerate(oyun.hayaletler)
                 if h["bekleme"] == 0]
        gelecek_hayalet_adimi = ((oyun.hamle + 1) % HAYALET_HAREKET_ARALIGI == 0)
        adaylar = {}
        for yon, (dr, dc, _aci) in YONLER.items():
            hedef = (p[0] + dr, p[1] + dc)
            if not gecerli_konum(hedef):
                continue
            # Enerji, hedef karedeki carpismadan ONCE etkinlesir.
            guclu = oyun.guc > 0 or hedef in oyun.enerjiler
            kalan_guc = ENERJI_SURESI if hedef in oyun.enerjiler else oyun.guc
            mesafeler = bfs_mesafeleri(hedef)
            kalan_yemek = oyun.yemekler - {hedef}
            kalan_enerji = oyun.enerjiler - {hedef}
            parcalar = {}
            parcalar["yemek"] = 24.0 if hedef in oyun.yemekler else 0.0
            parcalar["enerji"] = 75.0 if hedef in oyun.enerjiler else 0.0
            parcalar["yakalama"] = (120.0 if guclu and any(
                hedef == h["konum"] for _, h in canli) else 0.0)

            # Tek adimlik odulu degil, ilerideki yemeklere ulasabilmeyi de dusun.
            dy = min((mesafeler.get(q, 999) for q in kalan_yemek), default=999)
            de = min((mesafeler.get(q, 999) for q in kalan_enerji), default=999)
            parcalar["yemek_hedefi"] = 35.0 / (1 + dy) if dy < 999 else 0.0
            # Gucluyken yeni topa hemen gitmeyi zorunlu kilmayalim.
            parcalar["enerji_hedefi"] = ((95.0 if not guclu else 35.0) / (1 + de)
                                            if de < 999 else 0.0)

            hayalet_uzakliklari = [mesafeler.get(h["konum"], 999)
                                  for _, h in canli]
            yakin_hayalet = min(hayalet_uzakliklari, default=999)
            parcalar["hayalet_hedefi"] = (
                14.0 / (1 + yakin_hayalet) if guclu and yakin_hayalet < kalan_guc
                else 0.0)

            kesin_carpisma = any(hedef == h["konum"] for _, h in canli)
            if not guclu:
                if gelecek_hayalet_adimi:
                    # Kirmizinin hedefe bir adim gelmesi tamamen ongorulebilir.
                    for i, h in canli:
                        if i == 0 and bfs_ilk_adim(h["konum"], hedef) == hedef:
                            kesin_carpisma = True
                parcalar["kesin_risk"] = -250.0 if kesin_carpisma else 0.0
                # Rastgele hayaletin tum olasi komsularina esit sans taniriz.
                mavi_risk = 0.0
                if gelecek_hayalet_adimi:
                    for i, h in canli:
                        if i == 1:
                            olasilik_konumlari = komsular(h["konum"])
                            if hedef in olasilik_konumlari:
                                mavi_risk = -160.0 / len(olasilik_konumlari)
                parcalar["rastgele_risk"] = mavi_risk
                parcalar["yakinlik_riski"] = (
                    -58.0 / (yakin_hayalet + 0.35) ** 2
                    if yakin_hayalet < 999 else 0.0)
            else:
                parcalar["kesin_risk"] = 0.0
                parcalar["rastgele_risk"] = 0.0
                parcalar["yakinlik_riski"] = 0.0

            parcalar["tekrar"] = -3.0 * min(self.ziyaret[hedef], 15)
            parcalar["hareket"] = float(HAREKET_BEDELI)
            adaylar[yon] = (sum(parcalar.values()), parcalar)

        self.son_faydalar = {yon: round(a[0], 2) for yon, a in adaylar.items()}
        if not adaylar:
            return None, 0.0
        # Eslik halinde yon sirasi sabittir; rastgele karar vermiyoruz.
        secilen = max(adaylar, key=lambda yon: adaylar[yon][0])
        return secilen, adaylar[secilen][0]


def kullanilabilir_ekran(pencere):
    """Windows gorev cubugu haric ekrani bul; diger sistemlerde pay birak."""
    genislik = pencere.winfo_screenwidth()
    yukseklik = pencere.winfo_screenheight()
    sol, ust = 0, 0
    # Windows'ta SPI_GETWORKAREA, gorev cubugunu hesaba katar.
    try:
        import ctypes
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                        ("right", wintypes.LONG), ("bottom", wintypes.LONG)]

        alan = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(48, 0,
                                                      ctypes.byref(alan), 0):
            genislik = min(genislik, alan.right - alan.left)
            yukseklik = min(yukseklik, alan.bottom - alan.top)
            sol, ust = max(0, alan.left), max(0, alan.top)
        else:
            yukseklik -= 70
    except (AttributeError, ImportError, OSError):
        yukseklik -= 55
    return sol, ust, max(350, genislik), max(420, yukseklik)


class PacmanArayuz:
    def __init__(self, pencere):
        self.pencere = pencere
        self.pencere.title("PACMAN | INSAN ve YAPAY ZEKA")
        self.pencere.configure(bg="#0B1020")
        self.pencere.resizable(False, False)
        self.ekran_sol, self.ekran_ust, self.ekran_en, self.ekran_boy = kullanilabilir_ekran(pencere)
        # Basliklar, bilgi satirlari ve butonlar icin yaklasik 315 px ayrilir.
        # 15x15 harita, kalan yukseklige gore otomatik kucultulur.
        self.kare = max(12, min(KARE, (self.ekran_en - 45) // 15,
                                 (self.ekran_boy - 315) // 15))
        self.oyun = OyunMantigi()
        # Seed her yeni karsilastirmada farkli, iki oyuncunun turunda AYNI.
        self.tohum_ureteci = random.SystemRandom()
        self.senaryo_no = 0
        self.senaryo_tohumu = self.tohum_ureteci.randrange(1, 1_000_000_000)
        self.senaryoyu_uygula()
        self.ajan = UtilityBasedAgent()
        self.sira = []
        self.tur_no = -1
        self.sonuclar = {}
        self.ai_zamanlayici = None
        self.tur_kaydedildi = False
        self.aktif_oyuncu = None

        # Sabit yukseklikli alt alan: AI bilgileri degisse de butonlar kaymaz.
        tk.Label(pencere, text="PACMAN", font=("Arial", 20, "bold"),
                 fg="#FFD447", bg="#0B1020").pack(pady=(3, 0))
        self.baslik = tk.Label(pencere, text="Ilk oyuncuyu sec",
                               font=("Arial", 10, "bold"), fg="#DCEAFF", bg="#0B1020")
        self.baslik.pack(pady=0)
        self.satir1 = tk.Label(pencere, text="PUAN: 0     SURE: 0.0 sn",
                               font=("Consolas", 10, "bold"), bg="#0B1020", fg="#E8F0FF")
        self.satir1.pack(pady=(2, 0))
        self.satir2 = tk.Label(pencere, text="", font=("Consolas", 10, "bold"),
                               bg="#0B1020", fg="#E8F0FF")
        self.satir2.pack(pady=0)
        self.tuval = tk.Canvas(pencere, width=15*self.kare, height=15*self.kare,
                               bg="#071025", highlightthickness=0)
        self.tuval.pack(padx=6, pady=(3, 2))
        self.bilgi = tk.Label(pencere, text="", bg="#0B1020", fg="#A7B9DC",
                              font=("Arial", 9), wraplength=15*self.kare + 30, height=2)
        self.bilgi.pack(pady=0)
        self.ai_bilgi = tk.Label(pencere, text="", bg="#0B1020", fg="#54D6FF",
                                 font=("Consolas", 8), height=3)
        self.ai_bilgi.pack(pady=0)
        self.sonuc_label = tk.Label(pencere, text="", bg="#0B1020", fg="#FFD447",
                                    font=("Arial", 9, "bold"), justify="center",
                                    wraplength=15*self.kare + 30, height=3)
        self.sonuc_label.pack(pady=0)
        self.butonlar = tk.Frame(pencere, bg="#0B1020")
        self.butonlar.pack(pady=(1, 4))
        self.pencere.bind("<KeyPress>", self.tus)
        self.baslangic_ekrani()
        self.ekrana_sigdir()
        self.saati_guncelle()

    def ekrana_sigdir(self):
        """Ekran kucukse haritayi gercek Tk boyut olcumune gore yeniden olcekle."""
        self.pencere.update_idletasks()
        # Ekran ust-alt iceriginden 12 px guvenlik mesafesi birak.
        sinir = self.ekran_boy - 12
        for _ in range(15):
            tasma = self.pencere.winfo_reqheight() - sinir
            if tasma <= 0 or self.kare <= 12:
                break
            azalt = max(1, (tasma + 14) // 15)
            self.kare = max(12, self.kare - azalt)
            self.tuval.config(width=15*self.kare, height=15*self.kare)
            self.bilgi.config(wraplength=15*self.kare + 30)
            self.sonuc_label.config(wraplength=15*self.kare + 30)
            self.pencere.update_idletasks()
        self.ciz()
        en = self.pencere.winfo_reqwidth()
        boy = self.pencere.winfo_reqheight()
        x = self.ekran_sol + max(0, (self.ekran_en - en)//2)
        y = self.ekran_ust + max(0, (self.ekran_boy - boy)//2)
        self.pencere.geometry(f"{en}x{boy}+{x}+{y}")

    def senaryoyu_uygula(self):
        ad, konumlar = SENARYOLAR[self.senaryo_no]
        self.oyun.hayalet_baslangiclari = konumlar
        self.oyun.rastgelelik_tohumu = self.senaryo_tohumu

    def yeni_senaryo(self):
        """Yeni karsilastirma: senaryo degisir, tohum yenilenir."""
        self.ai_durdur()
        self.senaryo_no = (self.senaryo_no + 1) % len(SENARYOLAR)
        self.senaryo_tohumu = self.tohum_ureteci.randrange(1, 1_000_000_000)
        self.senaryoyu_uygula()
        self.baslangic_ekrani()

    def senaryo_metni(self):
        ad, _ = SENARYOLAR[self.senaryo_no]
        return f"SENARYO {self.senaryo_no + 1}: {ad} | KOD: {self.senaryo_tohumu}"

    def buton(self, yazi, komut, renk="#2346B0"):
        tk.Button(self.butonlar, text=yazi, command=komut,
                  bg=renk, fg="white", font=("Arial", 9, "bold"),
                  relief="flat", padx=11, pady=5).pack(side="left", padx=4)

    def butonlari_temizle(self):
        for b in self.butonlar.winfo_children():
            b.destroy()

    def ai_durdur(self):
        if self.ai_zamanlayici is not None:
            self.pencere.after_cancel(self.ai_zamanlayici)
            self.ai_zamanlayici = None

    def baslangic_ekrani(self):
        self.ai_durdur()
        self.sira = []
        self.tur_no = -1
        self.aktif_oyuncu = None
        self.sonuclar.clear()
        self.tur_kaydedildi = False
        self.oyun.sifirla()
        self.ajan.sifirla()
        self.baslik.config(text="HANGISI ONCE OYNASIN?")
        self.bilgi.config(text="YON TUSLARI: insan  |  AI: otomatik  |  Mavi: duvar  Yesil: enerji")
        self.ai_bilgi.config(text=self.senaryo_metni())
        self.sonuc_label.config(text="Insan ve AI ayni haritada sirayla oynar.")
        self.butonlari_temizle()
        self.buton("INSAN ONCE", lambda: self.oyunu_baslat("INSAN"))
        self.buton("AI ONCE", lambda: self.oyunu_baslat("AI"), "#196F77")
        self.buton("SENARYO DEGISTIR", self.yeni_senaryo, "#6B4FB1")
        self.guncelle()

    def oyunu_baslat(self, ilk):
        self.sira = [ilk, "AI" if ilk == "INSAN" else "INSAN"]
        self.tur_no = 0
        self.yeni_tur()

    def yeni_tur(self):
        self.ai_durdur()
        self.oyun.sifirla()
        self.ajan.sifirla()
        self.tur_kaydedildi = False
        self.aktif_oyuncu = self.sira[self.tur_no]
        self.baslik.config(text=f"{self.tur_no+1}/2. TUR  |  OYUNCU: {self.aktif_oyuncu}")
        self.sonuc_label.config(text="")
        self.ai_bilgi.config(text=self.senaryo_metni())
        self.bilgi.config(text=("YON TUSLARI ile oyna" if self.aktif_oyuncu == "INSAN"
                                else "AI: fayda fonksiyonu ile karar veriyor"))
        self.butonlari_temizle()
        self.buton("BASA DON", self.baslangic_ekrani)
        self.guncelle()
        self.pencere.focus_set()
        if self.aktif_oyuncu == "AI":
            self.ai_zamanlayici = self.pencere.after(AI_HIZI_MS, self.ai_adimi)

    def tus(self, olay):
        if self.aktif_oyuncu != "INSAN" or self.oyun.bitti:
            return
        if self.oyun.hareket_yap(olay.keysym):
            self.guncelle()
            self.tur_sonu_kontrol()

    def ai_adimi(self):
        self.ai_zamanlayici = None
        if self.aktif_oyuncu != "AI" or self.oyun.bitti:
            return
        yon, fayda = self.ajan.hareket_sec(self.oyun)
        if yon is None:
            # Gecerli hareket kalirsa oyun basarisi olmayacaktir.
            self.oyun.bitir(False)
            self.oyun.mesaj = "AI ICIN GECERLI HAREKET YOK"
        else:
            sirali = list(self.ajan.son_faydalar.items())
            aday_satirlari = [
                "  |  ".join(f"{YON_ADLARI[k]}: {v:.1f}"
                            for k, v in sirali[i:i+2])
                for i in range(0, len(sirali), 2)
            ]
            self.ai_bilgi.config(text=(
                f"AI SECIMI: {YON_ADLARI[yon]}   FAYDA: {fayda:.1f}\n"
                + "\n".join(aday_satirlari)))
            self.oyun.hareket_yap(yon)
        self.guncelle()
        self.tur_sonu_kontrol()
        if not self.oyun.bitti:
            self.ai_zamanlayici = self.pencere.after(AI_HIZI_MS, self.ai_adimi)

    def tur_sonu_kontrol(self):
        if not self.oyun.bitti or self.tur_kaydedildi:
            return
        self.ai_durdur()
        self.tur_kaydedildi = True
        self.sonuclar[self.aktif_oyuncu] = {
            "kazandi": self.oyun.kazandi,
            "puan": self.oyun.puan,
            "sure": self.oyun.gecen_sure(),
            "hamle": self.oyun.hamle,
            "kalan": len(self.oyun.yemekler) + len(self.oyun.enerjiler),
        }
        self.butonlari_temizle()
        if self.tur_no == 0:
            self.sonuc_label.config(text=(
                f"{self.aktif_oyuncu}: {self.oyun.puan} PUAN  |  "
                f"{'TAMAMLANDI' if self.oyun.kazandi else 'BITIREMEDI'}\n"
                "Ikinci oyuncu icin ayni baslangic ortami hazirlanacak."
            ))
            self.buton("DIGER TURA GEC", self.diger_tur)
            self.buton("BASA DON", self.baslangic_ekrani)
        else:
            self.sonuc_ekrani()

    def diger_tur(self):
        self.tur_no = 1
        self.yeni_tur()

    @staticmethod
    def kazanan_belirle(sonuclar):
        insan, ai = sonuclar["INSAN"], sonuclar["AI"]
        if insan["kazandi"] != ai["kazandi"]:
            return "INSAN" if insan["kazandi"] else "AI"
        if insan["puan"] != ai["puan"]:
            return "INSAN" if insan["puan"] > ai["puan"] else "AI"
        if insan["sure"] != ai["sure"]:
            return "INSAN" if insan["sure"] < ai["sure"] else "AI"
        return "BERABERLIK"

    def sonuc_ekrani(self):
        kazanan = self.kazanan_belirle(self.sonuclar)
        insan, ai = self.sonuclar["INSAN"], self.sonuclar["AI"]
        self.baslik.config(text="KARSILASTIRMA SONUCU")
        self.ai_bilgi.config(text=self.senaryo_metni() + "\nInsan ve AI ayni senaryoda oynadi")
        # Sonuc satirlari dar ekranlarda da uc satirda gorunmeli.
        self.sonuc_label.config(text=(
            f"INSAN: {insan['puan']}p / {insan['sure']:.1f}sn / "
            f"{'BITIRDI' if insan['kazandi'] else 'BITIREMEDI'}\n"
            f"AI: {ai['puan']}p / {ai['sure']:.1f}sn / "
            f"{'BITIRDI' if ai['kazandi'] else 'BITIREMEDI'}\n"
            f"KAZANAN: {kazanan}"
        ))
        self.buton("AYNI SENARYO", self.baslangic_ekrani)
        self.buton("YENI SENARYO", self.yeni_senaryo, "#196F77")

    def saati_guncelle(self):
        self.satir1.config(text=f"PUAN: {self.oyun.puan:4d}      SURE: {self.oyun.gecen_sure():5.1f} sn")
        self.pencere.after(100, self.saati_guncelle)

    def guncelle(self):
        self.satir1.config(text=f"PUAN: {self.oyun.puan:4d}      SURE: {self.oyun.gecen_sure():5.1f} sn")
        self.satir2.config(text=(
            f"KALAN YEMEK: {len(self.oyun.yemekler)+len(self.oyun.enerjiler):3d}"
            f"    HAMLE: {self.oyun.hamle:3d}    GUC: {self.oyun.guc:2d}"))
        if self.oyun.bitti:
            self.bilgi.config(text=self.oyun.mesaj)
        self.ciz()

    def ciz(self):
        k = self.kare
        self.tuval.delete("all")
        for r, satir in enumerate(HARITA):
            for c, ch in enumerate(satir):
                x, y = c * k, r * k
                if ch == "#":
                    self.tuval.create_rectangle(x+2, y+2, x+k-2, y+k-2,
                                                fill="#183A9A", outline="#3977FF")
                elif (r, c) in self.oyun.yemekler:
                    cx, cy = x+k/2, y+k/2
                    self.tuval.create_oval(cx-k*0.09, cy-k*0.09,
                                           cx+k*0.09, cy+k*0.09,
                                           fill="#F4F6FF", outline="")
                elif (r, c) in self.oyun.enerjiler:
                    cx, cy = x+k/2, y+k/2
                    self.tuval.create_oval(cx-k*0.23, cy-k*0.23,
                                           cx+k*0.23, cy+k*0.23,
                                           fill="#46E89B", outline="#D0FFE7", width=2)

        for i, h in enumerate(self.oyun.hayaletler):
            if h["bekleme"]:
                continue
            r, c = h["konum"]
            x, y = c*k, r*k
            self.tuval.create_oval(x+4, y+4, x+k-4, y+k-4,
                                   fill=["#FF5964", "#39CCEF"][i], outline="")
            for gx in (x+0.39*k, x+0.66*k):
                ry = y + 0.41*k
                self.tuval.create_oval(gx-0.09*k, ry-0.09*k,
                                       gx+0.09*k, ry+0.09*k,
                                       fill="white", outline="")
                self.tuval.create_oval(gx-0.02*k, ry-0.015*k,
                                       gx+0.055*k, ry+0.055*k,
                                       fill="#18264D", outline="")
        r, c = self.oyun.pacman
        x, y = c*k, r*k
        self.tuval.create_arc(x+4, y+4, x+k-4, y+k-4,
                              start=self.oyun.yuz_acisi, extent=290,
                              style=tk.PIESLICE,
                              fill="#FFD447" if self.oyun.guc == 0 else "#FFB347",
                              outline="")
        if self.oyun.bitti:
            orta = 15*k/2
            self.tuval.create_rectangle(9, orta-44, 15*k-9, orta+44,
                                        fill="#12254E", outline="#FFD447", width=2)
            self.tuval.create_text(orta, orta-14, text=self.oyun.mesaj,
                                   font=("Arial", 9, "bold"), fill="#FFD447")
            self.tuval.create_text(orta, orta+21,
                                   text=f"PUAN: {self.oyun.puan} | SURE: {self.oyun.gecen_sure():.1f} sn",
                                   font=("Arial", 9), fill="white")


if __name__ == "__main__":
    root = tk.Tk()
    PacmanArayuz(root)
    root.mainloop()
