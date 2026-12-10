"""
Türkiye'de elektrikli araç stoku ile şarj soketi sayısı arasındaki ilişki:
durağanlık, eşbütünleşme ve hata düzeltme modeli (ECM) ek analizi.

Veri : ../analiz_verisi/aylik_turkiye.csv (EPDK aylık raporları, Haziran 2023 - Eylül 2026, n = 40)
Çıktı: ciktilar/ klasörüne tablolar (CSV), grafikler (PNG) ve ozet.json

Windows'ta çalıştırma (proje klasöründe, .venv kurulduktan sonra):
    .venv\\Scripts\\python -m pip install -r zaman_serisi\\requirements_ek.txt
    .venv\\Scripts\\python zaman_serisi\\zaman_serisi_analizi.py

Başka bir veri yolu vermek için:
    py zaman_serisi_analizi.py --veri "C:\\yol\\aylik_turkiye.csv"
"""

import argparse
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekran olmadan PNG üretmek için
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, acorr_ljungbox, het_breuschpagan
from statsmodels.stats.stattools import jarque_bera
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.stattools import adfuller, coint, kpss
from statsmodels.tsa.vector_ar.vecm import coint_johansen

# statsmodels sürümleri arasındaki API geçiş uyarıları (sonucu etkilemez)
warnings.filterwarnings("ignore", category=FutureWarning)

KLASOR = Path(__file__).resolve().parent
RENK_ARAC = "#257de0"   # mavi: elektrikli araç
RENK_SOKET = "#f47230"  # turuncu: şarj soketi
RENK_METIN = "#333333"
RENK_IZGARA = "#e5e5e5"


# ---------------------------------------------------------------------------
# 1) Veri
# ---------------------------------------------------------------------------
def veriyi_oku(veri_yolu: Path) -> pd.DataFrame:
    """Aylık tabloyu okur, tarihe göre sıralar ve analiz serilerini ekler."""
    tablo = pd.read_csv(veri_yolu, encoding="utf-8-sig")
    tablo["ay"] = pd.PeriodIndex(tablo["ay"], freq="M")
    tablo = tablo.sort_values("ay").set_index("ay")

    # Ay atlanmış mı? Zaman serisi testleri ardışık gözlem varsayar.
    beklenen = pd.period_range(tablo.index.min(), tablo.index.max(), freq="M")
    assert len(beklenen) == len(tablo), "Aylık seride eksik ay var."

    seriler = pd.DataFrame(index=tablo.index)
    seriler["arac"] = tablo["elektrikli_arac_sayisi"].astype(float)
    seriler["soket"] = tablo["toplam_soket_sayisi"].astype(float)
    seriler["ln_arac"] = np.log(seriler["arac"])
    seriler["ln_soket"] = np.log(seriler["soket"])
    return seriler


def schwert_max_gecikme(n: int) -> int:
    """ADF için üst gecikme sınırı (Schwert kuralı): 12 * (n/100)^(1/4)."""
    return int(np.floor(12 * (n / 100) ** 0.25))


# ---------------------------------------------------------------------------
# 2) Birim kök testleri: ADF (H0: birim kök var) ve KPSS (H0: durağan)
# ---------------------------------------------------------------------------
def birim_kok_tablosu(seriler: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for ad in ["ln_arac", "ln_soket", "arac", "soket"]:
        donusumler = {
            "düzey": seriler[ad],
            "1. fark": seriler[ad].diff().dropna(),
            "2. fark": seriler[ad].diff().diff().dropna(),
        }
        for donusum, y in donusumler.items():
            for deterministik in ["c", "ct"]:  # c: sabit, ct: sabit + trend
                max_gecikme = schwert_max_gecikme(len(y))
                adf_aic = adfuller(y, regression=deterministik, autolag="AIC", maxlag=max_gecikme)
                adf_bic = adfuller(y, regression=deterministik, autolag="BIC", maxlag=max_gecikme)
                with warnings.catch_warnings():
                    # KPSS p-değeri tablo dışına çıkınca uyarı verir; p 0,01 veya 0,10'da kırpılır
                    warnings.simplefilter("ignore", InterpolationWarning)
                    kpss_sonuc = kpss(y, regression=deterministik, nlags="auto")
                satirlar.append({
                    "seri": ad,
                    "donusum": donusum,
                    "deterministik": "sabit" if deterministik == "c" else "sabit+trend",
                    "n": len(y),
                    "adf_aic_t": adf_aic[0], "adf_aic_p": adf_aic[1], "adf_aic_gecikme": adf_aic[2],
                    "adf_bic_t": adf_bic[0], "adf_bic_p": adf_bic[1], "adf_bic_gecikme": adf_bic[2],
                    "adf_kritik_5": adf_aic[4]["5%"],
                    "kpss_istatistik": kpss_sonuc[0],
                    "kpss_p_kirpilmis": kpss_sonuc[1],
                    "kpss_kritik_5": kpss_sonuc[3]["5%"],
                })
    tablo = pd.DataFrame(satirlar)
    tablo["adf_aic_birim_kok_red_5"] = tablo["adf_aic_p"] < 0.05
    tablo["kpss_duraganlik_red_5"] = tablo["kpss_istatistik"] > tablo["kpss_kritik_5"]
    return tablo


# ---------------------------------------------------------------------------
# 3) Eşbütünleşme: Engle-Granger (iki yön, iki deterministik yapı) + Johansen
# ---------------------------------------------------------------------------
def engle_granger_tablosu(seriler: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for olcek, (a, s) in {"log": ("ln_arac", "ln_soket"), "düzey": ("arac", "soket")}.items():
        for bagimli, bagimsiz in [(s, a), (a, s)]:
            for trend in ["c", "ct"]:
                t_ist, p, kritik = coint(seriler[bagimli], seriler[bagimsiz], trend=trend,
                                         autolag="AIC", maxlag=schwert_max_gecikme(len(seriler)))
                satirlar.append({
                    "olcek": olcek, "bagimli": bagimli, "bagimsiz": bagimsiz,
                    "deterministik": "sabit" if trend == "c" else "sabit+trend",
                    "eg_t": t_ist, "eg_p": p, "kritik_5": kritik[1],
                    "esbutunlesme_5": p < 0.05,
                })
    return pd.DataFrame(satirlar)


def johansen_tablosu(seriler: pd.DataFrame) -> pd.DataFrame:
    """Johansen iz testi (VECM'de 1 fark gecikmesi). det: 0 = sabit, 1 = sabit + trend."""
    satirlar = []
    for olcek, kolonlar in {"log": ["ln_arac", "ln_soket"], "düzey": ["arac", "soket"]}.items():
        for det in [0, 1]:
            with warnings.catch_warnings():
                # statsmodels özdeğerleri karmaşık tipte tutuyor; sanal kısımlar 0 (kontrol edildi)
                warnings.simplefilter("ignore", np.exceptions.ComplexWarning)
                sonuc = coint_johansen(seriler[kolonlar], det_order=det, k_ar_diff=1)
            for r in range(2):
                satirlar.append({
                    "olcek": olcek, "deterministik": "sabit" if det == 0 else "sabit+trend",
                    "H0": f"r <= {r}", "iz_istatistigi": sonuc.lr1[r], "kritik_5": sonuc.cvt[r, 1],
                    "H0_red_5": sonuc.lr1[r] > sonuc.cvt[r, 1],
                })
    return pd.DataFrame(satirlar)


# ---------------------------------------------------------------------------
# 4) İki adımlı Engle-Granger ECM
# ---------------------------------------------------------------------------
def ecm_kur(seriler: pd.DataFrame, bagimli: str, bagimsiz: str):
    """
    1. adım (uzun dönem): y_t = a + b x_t + u_t
    2. adım (kısa dönem):
       dy_t = c + g * u_{t-1} + b0 dx_t + b1 dx_{t-1} + f1 dy_{t-1} + e_t
    g < 0 ve anlamlı ise sapmalar uzun dönem dengeye doğru düzeltiliyor demektir.
    Standart hatalar olası değişen varyans ve otokorelasyona karşı Newey-West (HAC, 3 gecikme). Sonuçlar keşifseldir: EG serilerin I(1) olduğunu varsayar.
    """
    y, x = seriler[bagimli], seriler[bagimsiz]
    uzun_donem = sm.OLS(y, sm.add_constant(x)).fit()
    kalinti = uzun_donem.resid

    kisa = pd.DataFrame({
        "dy": y.diff(),
        "ect_1": kalinti.shift(1),
        "dx": x.diff(),
        "dx_1": x.diff().shift(1),
        "dy_1": y.diff().shift(1),
    }).dropna()
    X = sm.add_constant(kisa[["ect_1", "dx", "dx_1", "dy_1"]])
    ols = sm.OLS(kisa["dy"], X).fit()
    hac = sm.OLS(kisa["dy"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})

    lb = acorr_ljungbox(ols.resid, lags=[6], return_df=True)
    bg = acorr_breusch_godfrey(ols, nlags=4)
    jb = jarque_bera(ols.resid)
    bp = het_breuschpagan(ols.resid, X)

    katsayilar = pd.DataFrame({
        "katsayi": hac.params, "hac_std_hata": hac.bse, "hac_t": hac.tvalues, "hac_p": hac.pvalues,
        "ols_std_hata": ols.bse, "ols_p": ols.pvalues,
    })
    tani = {
        "n": int(ols.nobs), "R2": ols.rsquared,
        "ljung_box_6_p": float(lb["lb_pvalue"].iloc[0]),
        "breusch_godfrey_4_p": float(bg[1]),
        "jarque_bera_p": float(jb[1]),
        "breusch_pagan_p": float(bp[1]),
        "uzun_donem_sabit": float(uzun_donem.params.iloc[0]),
        "uzun_donem_egim": float(uzun_donem.params.iloc[1]),
    }
    return katsayilar, tani, kalinti


# ---------------------------------------------------------------------------
# 5) Büyüme oranları arasındaki korelasyon
# ---------------------------------------------------------------------------
def fisher_z_araligi(r: float, n: int, guven: float = 0.95):
    z = np.arctanh(r)
    se = 1 / np.sqrt(n - 3)
    k = stats.norm.ppf(0.5 + guven / 2)
    return float(np.tanh(z - k * se)), float(np.tanh(z + k * se))


def trendden_arindir(seri: pd.Series) -> pd.Series:
    """Seriden doğrusal zaman trendini çıkarır (OLS kalıntısı)."""
    t = np.arange(len(seri))
    model = sm.OLS(seri.values, sm.add_constant(t)).fit()
    return pd.Series(model.resid, index=seri.index)


def buyume_korelasyonlari(seriler: pd.DataFrame):
    g_arac = seriler["ln_arac"].diff().dropna() * 100   # aylık log büyüme, yaklaşık %
    g_soket = seriler["ln_soket"].diff().dropna() * 100

    satirlar = []
    for etiket, a, s in [
        ("ham büyüme oranları", g_arac, g_soket),
        ("trendden arındırılmış büyüme", trendden_arindir(g_arac), trendden_arindir(g_soket)),
    ]:
        r, p = stats.pearsonr(a, s)
        alt, ust = fisher_z_araligi(r, len(a))
        rho, p_rho = stats.spearmanr(a, s)
        satirlar.append({"karsilastirma": etiket, "n": len(a), "pearson_r": r, "p": p,
                         "ci95_alt": alt, "ci95_ust": ust, "spearman_rho": rho, "spearman_p": p_rho})

    # Çapraz korelasyon: corr(soket büyümesi_t, araç büyümesi_{t-k})
    # k > 0: araç önce hareket ediyor; k < 0: soket önce hareket ediyor
    a_ar, s_ar = trendden_arindir(g_arac), trendden_arindir(g_soket)
    capraz = []
    for k in range(-3, 4):
        cift = pd.concat([s_ar, a_ar.shift(k)], axis=1).dropna()
        r, p = stats.pearsonr(cift.iloc[:, 0], cift.iloc[:, 1])
        capraz.append({"gecikme_k": k, "n": len(cift), "r": r, "p": p})
    return pd.DataFrame(satirlar), pd.DataFrame(capraz), g_arac, g_soket


# ---------------------------------------------------------------------------
# 6) Grafikler
# ---------------------------------------------------------------------------
def eksen_sadelestir(ax):
    for kenar in ["top", "right"]:
        ax.spines[kenar].set_visible(False)
    ax.spines["left"].set_color("#999999")
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(colors=RENK_METIN, labelsize=9)
    ax.grid(axis="y", color=RENK_IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    # Tarih ekseniyse 6 ayda bir, "2024-01" biçiminde etiket
    if isinstance(ax.xaxis.get_major_locator(), mdates.AutoDateLocator):
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))


def tarih_ekseni(index):
    return index.to_timestamp()


def grafik_endeks(seriler, hedef):
    """İki seri farklı ölçekte; çift eksen yerine Haziran 2023 = 100 endeksi ve log eksen."""
    fig, ax = plt.subplots(figsize=(9, 4.8))
    t = tarih_ekseni(seriler.index)
    for kolon, renk, etiket in [("arac", RENK_ARAC, "Elektrikli araç stoku"),
                                ("soket", RENK_SOKET, "Toplam şarj soketi")]:
        endeks = seriler[kolon] / seriler[kolon].iloc[0] * 100
        ax.plot(t, endeks, color=renk, linewidth=2, label=etiket)
        ax.annotate(f"{etiket}: {endeks.iloc[-1]:.0f}", (t[-1], endeks.iloc[-1]),
                    xytext=(-6, 8), textcoords="offset points", ha="right", fontsize=9, color=RENK_METIN)
    ax.set_yscale("log")
    ax.set_ylabel("Endeks (Haziran 2023 = 100, log ölçek)", color=RENK_METIN)
    ax.set_title("Araç stoku ve soket sayısı: ortak başlangıca göre büyüme", loc="left", color=RENK_METIN)
    ax.legend(frameon=False, loc="upper left")
    eksen_sadelestir(ax)
    fig.tight_layout()
    fig.savefig(hedef, dpi=150)
    plt.close(fig)


def grafik_buyume(g_arac, g_soket, hedef):
    fig, ax = plt.subplots(figsize=(9, 4.8))
    t = tarih_ekseni(g_arac.index)
    ax.plot(t, g_arac, color=RENK_ARAC, linewidth=2, marker="o", markersize=4, label="Araç stoku")
    ax.plot(t, g_soket, color=RENK_SOKET, linewidth=2, marker="o", markersize=4, label="Şarj soketi")
    ax.set_ylabel("Aylık log büyüme (≈ %)", color=RENK_METIN)
    ax.set_title("Aylık büyüme oranları dönem boyunca düştü", loc="left", color=RENK_METIN)
    ax.legend(frameon=False)
    eksen_sadelestir(ax)
    fig.tight_layout()
    fig.savefig(hedef, dpi=150)
    plt.close(fig)


def grafik_acf_pacf(seriler, hedef):
    satirlar = [
        ("ln_arac", "ln(araç) düzey"),
        ("ln_arac_d1", "Δ ln(araç)"),
        ("ln_soket", "ln(soket) düzey"),
        ("ln_soket_d1", "Δ ln(soket)"),
    ]
    veri = {
        "ln_arac": seriler["ln_arac"], "ln_arac_d1": seriler["ln_arac"].diff().dropna(),
        "ln_soket": seriler["ln_soket"], "ln_soket_d1": seriler["ln_soket"].diff().dropna(),
    }
    fig, eksenler = plt.subplots(4, 2, figsize=(10, 11))
    for i, (anahtar, baslik) in enumerate(satirlar):
        renk = RENK_ARAC if "arac" in anahtar else RENK_SOKET
        y = veri[anahtar]
        gecikme = min(12, len(y) // 2 - 1)
        plot_acf(y, ax=eksenler[i, 0], lags=gecikme, color=renk, vlines_kwargs={"colors": renk})
        plot_pacf(y, ax=eksenler[i, 1], lags=gecikme, method="ywm", color=renk,
                  vlines_kwargs={"colors": renk})
        for ax, tur in zip(eksenler[i], ["ACF", "PACF"]):
            ax.set_title("")  # statsmodels'in varsayılan ortadaki başlığını kaldır
            ax.set_title(f"{tur}: {baslik}", loc="left", fontsize=10, color=RENK_METIN)
            for bant in ax.collections:  # güven bandını griye çevir
                if bant.__class__.__name__ in ("PolyCollection", "FillBetweenPolyCollection"):
                    bant.set_facecolor("#d9d9d9")
            eksen_sadelestir(ax)
    fig.suptitle("Korelogramlar (gölge: %95 güven bandı)", x=0.02, ha="left", color=RENK_METIN)
    fig.tight_layout()
    fig.savefig(hedef, dpi=150)
    plt.close(fig)


def grafik_kalinti(kalinti_log, kalinti_duzey, hedef):
    fig, eksenler = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, kalinti, baslik in [
        (eksenler[0], kalinti_log, "Log model: ln(soket) = a + b·ln(araç) + u"),
        (eksenler[1], kalinti_duzey, "Düzey model: soket = a + b·araç + u"),
    ]:
        ax.plot(tarih_ekseni(kalinti.index), kalinti, color=RENK_SOKET, linewidth=2)
        ax.axhline(0, color="#999999", linewidth=1)
        ax.set_title(baslik, loc="left", fontsize=10, color=RENK_METIN)
        eksen_sadelestir(ax)
    fig.suptitle("Uzun dönem regresyon kalıntıları (durağan olmalı ki eşbütünleşme olsun)",
                 x=0.02, ha="left", color=RENK_METIN)
    fig.tight_layout()
    fig.savefig(hedef, dpi=150)
    plt.close(fig)


def grafik_capraz(capraz, hedef):
    n = int(capraz["n"].min())
    sinir = 1.96 / np.sqrt(n)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(capraz["gecikme_k"], capraz["r"], width=0.5, color=RENK_ARAC)
    ax.axhline(sinir, color="#999999", linestyle="--", linewidth=1)
    ax.axhline(-sinir, color="#999999", linestyle="--", linewidth=1)
    ax.axhline(0, color="#999999", linewidth=1)
    ax.set_xlabel("k (k > 0: araç büyümesi k ay önce)", color=RENK_METIN)
    ax.set_ylabel("Pearson r", color=RENK_METIN)
    ax.set_title("Trendden arındırılmış büyümeler: corr(soket(t), araç(t−k))", loc="left", color=RENK_METIN)
    eksen_sadelestir(ax)
    fig.tight_layout()
    fig.savefig(hedef, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Ana akış
# ---------------------------------------------------------------------------
def main():
    ayrac = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayrac.add_argument("--veri", type=Path, default=KLASOR.parent / "analiz_verisi" / "aylik_turkiye.csv")
    ayrac.add_argument("--cikti", type=Path, default=KLASOR / "ciktilar")
    arg = ayrac.parse_args()

    cikti = arg.cikti
    grafik = cikti / "grafikler"
    grafik.mkdir(parents=True, exist_ok=True)

    seriler = veriyi_oku(arg.veri)
    print(f"Veri: {len(seriler)} ay, {seriler.index.min()} - {seriler.index.max()}")

    birim_kok = birim_kok_tablosu(seriler)
    birim_kok.to_csv(cikti / "birim_kok_testleri.csv", index=False, encoding="utf-8-sig")

    eg = engle_granger_tablosu(seriler)
    eg.to_csv(cikti / "engle_granger.csv", index=False, encoding="utf-8-sig")

    johansen = johansen_tablosu(seriler)
    johansen.to_csv(cikti / "johansen.csv", index=False, encoding="utf-8-sig")

    # ECM: eşbütünleşmenin 5%'te bulunduğu tek tanımlama (düzey, sabit, soket ~ araç).
    # Log tanımlamada eşbütünleşme bulunmadığı için ECM yalnızca karşılaştırma amaçlı raporlanır.
    ecm_duzey, tani_duzey, kalinti_duzey = ecm_kur(seriler, "soket", "arac")
    ecm_log, tani_log, kalinti_log = ecm_kur(seriler, "ln_soket", "ln_arac")
    ecm_duzey.to_csv(cikti / "ecm_duzey_soket_arac.csv", encoding="utf-8-sig")
    ecm_log.to_csv(cikti / "ecm_log_soket_arac_KARSILASTIRMA.csv", encoding="utf-8-sig")

    korelasyon, capraz, g_arac, g_soket = buyume_korelasyonlari(seriler)
    korelasyon.to_csv(cikti / "buyume_korelasyonu.csv", index=False, encoding="utf-8-sig")
    capraz.to_csv(cikti / "capraz_korelasyon.csv", index=False, encoding="utf-8-sig")

    grafik_endeks(seriler, grafik / "01_endeks_log.png")
    grafik_buyume(g_arac, g_soket, grafik / "02_aylik_buyume.png")
    grafik_acf_pacf(seriler, grafik / "03_acf_pacf.png")
    grafik_kalinti(kalinti_log, kalinti_duzey, grafik / "04_esbutunlesme_kalintilari.png")
    grafik_capraz(capraz, grafik / "05_capraz_korelasyon.png")

    ozet = {
        "n_ay": len(seriler),
        "ecm_duzey_tani": tani_duzey,
        "ecm_log_tani": tani_log,
        "ecm_duzey_ect": {"katsayi": float(ecm_duzey.loc["ect_1", "katsayi"]),
                          "hac_p": float(ecm_duzey.loc["ect_1", "hac_p"])},
        "ecm_log_ect": {"katsayi": float(ecm_log.loc["ect_1", "katsayi"]),
                        "hac_p": float(ecm_log.loc["ect_1", "hac_p"])},
    }
    (cikti / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    print("\n== Birim kök (ADF-AIC ve KPSS) ==")
    print(birim_kok[["seri", "donusum", "deterministik", "adf_aic_t", "adf_aic_p", "adf_aic_gecikme",
                     "adf_bic_p", "kpss_istatistik", "kpss_kritik_5"]].round(3).to_string(index=False))
    print("\n== Engle-Granger ==")
    print(eg.round(3).to_string(index=False))
    print("\n== Johansen ==")
    print(johansen.round(3).to_string(index=False))
    print("\n== ECM (düzey, soket ~ araç) ==")
    print(ecm_duzey.round(4).to_string())
    print(json.dumps(tani_duzey, indent=2, ensure_ascii=False))
    print("\n== ECM (log, karşılaştırma) ==")
    print(ecm_log.round(4).to_string())
    print(json.dumps(tani_log, indent=2, ensure_ascii=False))
    print("\n== Büyüme korelasyonu ==")
    print(korelasyon.round(3).to_string(index=False))
    print(capraz.round(3).to_string(index=False))
    print(f"\nÇıktılar: {cikti}")


if __name__ == "__main__":
    main()
