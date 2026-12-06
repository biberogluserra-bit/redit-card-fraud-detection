"""Zaman serisi tanı testleri, Diebold-Mariano karşılaştırması ve rapor şekilleri.

Önce deneyi_calistir.py çalıştırılmalıdır; bu betik sonuclar/tahminler.csv dosyasını okur.
Çıktılar:
  sonuclar/tani_testleri.csv   ADF, KPSS ve AR(24) artıklarına Ljung-Box sonuçları
  sonuclar/dm_testi.csv        AR(24) ile diğer yöntemlerin Diebold-Mariano karşılaştırması
  sekiller/sekil_1 ... 5.png   Rapordaki şekiller
Tüm testler yalnız eğitim dönemini (ilk 6.120 saat) kullanır; DM testi test dönemini kullanır.
"""
import csv
import logging
import warnings
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # eksik yazı tipi uyarılarını gizle
from scipy import stats
from statsmodels.tsa.stattools import adfuller, kpss, acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sonuclar"
FIG = ROOT / "sekiller"
TRAIN, VALID, TEST = 6120, 1320, 1320

# Raporla aynı model adları ve sıra (test MAE'ye göre)
MODELS = [("AR24", "AR(24)"), ("Base", "Önceki saat"), ("LSTM", "LSTM"),
          ("Boost", "Gradyan artırmalı ağaçlar"), ("RF", "Random Forest")]

INK, MUTED, GRID = "#1f2a44", "#5b6475", "#d9dee5"
ACTUAL, FORECAST, SERIES = "#1f2a44", "#c0501f", "#0f7b74"

plt.rcParams.update({
    "font.family": ["Calibri", "Carlito", "DejaVu Sans"], "font.size": 10,
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "savefig.dpi": 200, "savefig.bbox": "tight",
})


COMMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))  # Türkçe ondalık virgül


def write_rows(name, headings, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(headings)
        writer.writerows(rows)


def read_forecasts():
    with (OUT / "tahminler.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))
    header, values = rows[0], np.array(rows[1:], dtype=float)
    return header, values


def model_columns(header, values, model):
    idx = [i for i, name in enumerate(header) if name.startswith(model + "_")]
    return values[:, idx]


def ar24_residuals(train):
    """deneyi_calistir.autoregression ile aynı en küçük kareler AR(24), eğitim içi artıklar."""
    windows = np.lib.stride_tricks.sliding_window_view(train, 25)
    features = np.column_stack((np.ones(len(windows)), windows[:, :24]))
    coef = np.linalg.lstsq(features, windows[:, 24], rcond=None)[0]
    return windows[:, 24] - features @ coef, coef


def diebold_mariano(loss_a, loss_b, lags=24):
    """Mutlak hata kaybıyla DM testi; Newey-West (Bartlett) varyansı ve HLN düzeltmesi (h=1)."""
    d = loss_a - loss_b
    n = len(d)
    centred = d - d.mean()
    variance = centred @ centred / n
    for k in range(1, lags + 1):
        variance += 2 * (1 - k / (lags + 1)) * (centred[k:] @ centred[:-k]) / n
    statistic = d.mean() / np.sqrt(variance / n) * np.sqrt((n - 1) / n)
    p_value = 2 * stats.t.sf(abs(statistic), df=n - 1)
    return d.mean(), statistic, p_value


def diagnostics(y):
    train = y[:TRAIN]
    rows = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for regression, label in (("c", "sabit"), ("ct", "sabit + trend")):
            stat, p, lags, _, crit, _ = adfuller(train, regression=regression, autolag="AIC")
            rows.append(["ADF", label, stat, p, lags, crit["5%"],
                         "H0: birim kök var"])
        stat, p, lags, crit = kpss(train, regression="c", nlags="auto")
        rows.append(["KPSS", "sabit", stat, p, lags, crit["5%"],
                     "H0: seri durağan (p tablo sınırında, gerçek değer daha küçük olabilir)"])
    residuals, coef = ar24_residuals(train)
    # AR(24) artıklarında 24 katsayı tahmin edildiği için serbestlik derecesi gecikme - 24'tür
    # (model_df=24). 24. gecikmede serbestlik derecesi sıfır olduğundan test 48 ve 168 gecikmede yapılır.
    lb = acorr_ljungbox(residuals, lags=[48, 168], model_df=24)
    for lag, row in lb.iterrows():
        rows.append(["Ljung-Box (AR(24) artıkları, model_df=24)", f"{lag} gecikme, sd={lag - 24}",
                     row["lb_stat"], row["lb_pvalue"], lag, "", "H0: artıklar arasında otokorelasyon yok"])
    write_rows("tani_testleri.csv",
               ["test", "ayar", "istatistik", "p_degeri", "gecikme", "kritik_deger_5", "aciklama"], rows)
    return rows, coef


def dm_table(header, values):
    observed = values[VALID:, 1]
    losses = {}
    for model, _ in MODELS:
        forecasts = model_columns(header, values, model)[VALID:]
        # Tohumlu yöntemlerde her saatin kaybı beş çalıştırmanın mutlak hatalarının ortalamasıdır.
        losses[model] = np.abs(observed[:, None] - forecasts).mean(axis=1)
    rows = []
    for model, name in MODELS[1:]:
        mean_diff, statistic, p_value = diebold_mariano(losses["AR24"], losses[model])
        rows.append([name, losses[model].mean(), losses["AR24"].mean(), mean_diff, statistic, p_value])
    write_rows("dm_testi.csv", ["karsilastirilan_yontem", "yontem_MAE", "AR24_MAE",
                                "ortalama_kayip_farki", "DM_istatistigi", "p_degeri"], rows)
    return losses, rows


def figure_series(y):
    fig, ax = plt.subplots(figsize=(8.6, 3.2))
    days = np.arange(len(y)) / 24
    spans = [(0, TRAIN, "Eğitim", "#ffffff"), (TRAIN, TRAIN + VALID, "Doğrulama", "#eef1f4"),
             (TRAIN + VALID, len(y), "Test", "#e1e6ec")]
    top = y.max() * 1.12
    for start, end, label, color in spans:
        ax.axvspan(start / 24, end / 24, color=color, lw=0, zorder=0)
        ax.text((start + end) / 48, top * 0.97, label, ha="center", va="top", color=INK, fontsize=10)
        ax.hlines(y[start:end].mean(), start / 24, end / 24, colors=FORECAST, lw=1.5,
                  linestyles=(0, (4, 3)), zorder=3)
    ax.plot(days, y, color=SERIES, lw=0.6, zorder=2)
    ax.set_xlim(0, len(y) / 24)
    ax.set_ylim(0, top)
    ax.set_xlabel("Gün (kayıt sırası)")
    ax.set_ylabel("kWh")
    ax.plot([], [], color=FORECAST, lw=1.5, ls=(0, (4, 3)), label="Dönem ortalaması")
    ax.legend(loc="upper left", bbox_to_anchor=(0, 0.86), frameon=False)
    fig.savefig(FIG / "sekil_1_seri_ve_bolmeler.png")
    plt.close(fig)


def figure_first_week(y):
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    ax.plot(np.arange(168), y[:168], color=SERIES, lw=1.6)
    ax.set_xticks(np.arange(0, 169, 24))
    ax.set_xticklabels([f"{d}. gün" if d < 8 else "" for d in range(1, 9)], ha="left")
    ax.set_xlim(0, 167)
    ax.set_ylim(0, None)
    ax.set_ylabel("kWh")
    fig.savefig(FIG / "sekil_2_ilk_hafta.png")
    plt.close(fig)


def figure_acf(y):
    train = y[:TRAIN]
    band = 1.96 / np.sqrt(len(train))
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.0), gridspec_kw={"width_ratios": [3, 2]})
    for ax, values, title, ticks in (
            (axes[0], acf(train, nlags=192), "ACF (0–192 saat)", np.arange(0, 193, 24)),
            (axes[1], pacf(train, nlags=48, method="ywm"), "PACF (0–48 saat)", np.arange(0, 49, 12))):
        lags = np.arange(len(values))
        ax.axhspan(-band, band, color="#e1e6ec", lw=0)
        ax.vlines(lags, 0, values, color=SERIES, lw=1.0)
        ax.plot(lags, values, "o", color=SERIES, ms=2.2)
        ax.axhline(0, color=MUTED, lw=0.6)
        ax.set_title(title)
        ax.set_xticks(ticks)
        ax.set_xlabel("Gecikme (saat)")
        ax.set_ylim(-0.6, 1.05)
        ax.yaxis.set_major_formatter(COMMA)
    fig.tight_layout()
    fig.savefig(FIG / "sekil_3_acf_pacf.png")
    plt.close(fig)


def figure_first_test_day(header, values):
    observed = values[VALID:VALID + 24, 1]
    hours = np.arange(1, 25)
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 5.4), sharey=True)
    panels = [m for m in MODELS if m[0] != "Base"]
    for ax, (model, name) in zip(axes.ravel(), panels):
        forecast = model_columns(header, values, model)[VALID:VALID + 24].mean(axis=1)
        ax.axvspan(7.6, 8.4, color="#e1e6ec", lw=0)
        ax.plot(hours, observed, color=ACTUAL, lw=1.8, marker="o", ms=2.5, label="Gerçek tüketim")
        ax.plot(hours, forecast, color=FORECAST, lw=1.8, marker="o", ms=2.5, label="Model tahmini")
        ax.set_title(name)
        ax.set_xticks([1, 4, 8, 12, 16, 20, 24])
        ax.set_xlim(1, 24)
        ax.set_ylim(0, 210)
    axes[0, 0].set_ylabel("kWh")
    axes[1, 0].set_ylabel("kWh")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(1, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(FIG / "sekil_4_ilk_test_gunu.png")
    plt.close(fig)


def figure_boxplot(losses):
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    names = [name for _, name in MODELS]
    data = [losses[model] for model, _ in MODELS]
    positions = np.arange(len(data))[::-1]
    ax.boxplot(data, positions=positions, orientation="horizontal", whis=(5, 95), showfliers=False, widths=0.5,
               patch_artist=True, boxprops=dict(facecolor="#dbe9e8", edgecolor=SERIES, lw=1),
               medianprops=dict(color=SERIES, lw=2), whiskerprops=dict(color=SERIES, lw=1),
               capprops=dict(color=SERIES, lw=1))
    means = [d.mean() for d in data]
    ax.plot(means, positions, "D", color=FORECAST, ms=5, label="Ortalama (MAE)", zorder=3)
    for value, pos in zip(means, positions):
        ax.text(value, pos + 0.33, f"{value:.2f}".replace(".", ","), ha="center", color=INK, fontsize=9)
    ax.set_yticks(positions)
    ax.set_yticklabels(names)
    ax.set_xlabel("Saatlik mutlak hata (kWh)")
    ax.set_xlim(0, None)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(COMMA)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False)
    fig.savefig(FIG / "sekil_5_hata_kutu_grafigi.png")
    plt.close(fig)


def main():
    y = np.loadtxt(ROOT / "ABR_2019.csv", skiprows=1)
    if y.shape != (8760,):
        raise ValueError("Expected 8760 observations")
    header, values = read_forecasts()
    if values.shape[0] != VALID + TEST:
        raise ValueError("tahminler.csv beklenen 2.640 satırı içermiyor; önce deneyi_calistir.py çalıştırın.")
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    tests, coef = diagnostics(y)
    losses, dm_rows = dm_table(header, values)
    figure_series(y)
    figure_first_week(y)
    figure_acf(y)
    figure_first_test_day(header, values)
    figure_boxplot(losses)
    for row in tests:
        print(f"{row[0]:<42} {row[1]:<20} istatistik={row[2]:10.3f}  p={row[3]:.3g}")
    print(f"AR(24) katsayı toplamı: {coef[1:].sum():.4f}")
    for row in dm_rows:
        print(f"DM AR(24) vs {row[0]:<26} fark={row[3]:7.3f}  DM={row[4]:6.2f}  p={row[5]:.2g}")
    print("Şekiller:", FIG)


if __name__ == "__main__":
    main()
