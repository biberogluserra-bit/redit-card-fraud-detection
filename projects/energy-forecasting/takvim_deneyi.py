"""Ek deney: zaman bilgisi ve haftalık gecikme AR(24) modeline bir şey katıyor mu?

Dört doğrusal varyant aynı en küçük kareler kurulumuyla karşılaştırılır:
  A  AR(24)                       son 24 saatlik tüketim
  B  AR(24) + günlük/haftalık döngü  A + saatin 24'lük döngüdeki konumu (23 kukla)
                                     + günün 7'lik döngüdeki konumu (6 kukla)
  C  AR(24) + 168 saatlik konum      A + saatin 168'lik döngüdeki konumu (167 kukla)
  D  AR(24) + 168. gecikme           A + bir hafta önceki aynı saatin tüketimi

Döngü konumları yalnız kayıt sırasından hesaplanır. Gerçek tarih doğrulanamadığı için
"Pazartesi", "hafta sonu" veya "tatil" gibi etiketler kullanılmaz.

Karar kuralı: varyant, yalnız ilk 7.440 saati kullanan kayan köken doğrulamasında
(genişleyen pencere, 8 kat x 14 gün) en düşük ortalama MAE'ye göre seçilir. Test dönemi
(son 1.320 saat) daha önce görüldüğü için karar için kullanılmaz; tüm varyantların test
sonucu yalnız karşılaştırma amacıyla raporlanır.

Tüm varyantlar adil karşılaştırma için aynı hedef saatlerle (169. saatten itibaren) eğitilir.
Çıktılar: sonuclar/takvim_dogrulama.csv, sonuclar/takvim_test.csv
"""
import numpy as np

from deneyi_calistir import ROOT, OUT, TRAIN, VALID, metrics, write_rows
from istatistik_analizi import diebold_mariano

FIRST_TARGET = 168          # 168. gecikme için gereken en erken hedef saat (0 tabanlı indeks)
FOLDS, FOLD_HOURS = 8, 336  # 8 kat x 14 gün, son kat doğrulama döneminin sonunda biter


def dummies(values, levels):
    """İlk düzey referans olacak şekilde 0/1 kukla değişkenler."""
    return (values[:, None] == np.arange(1, levels)).astype(float)


def design_matrices(y):
    target = np.arange(FIRST_TARGET, len(y))
    lags = np.column_stack([y[target - k] for k in range(1, 25)])
    hour = dummies(target % 24, 24)
    day = dummies((target // 24) % 7, 7)
    week_hour = dummies(target % 168, 168)
    lag168 = y[target - 168][:, None]
    variants = {
        "A": ("AR(24)", lags),
        "B": ("AR(24) + günlük/haftalık döngü", np.column_stack((lags, hour, day))),
        "C": ("AR(24) + 168 saatlik konum", np.column_stack((lags, week_hour))),
        "D": ("AR(24) + 168. gecikme", np.column_stack((lags, lag168))),
    }
    return target, variants


def fit_predict(y, target, features, train_end, start, end):
    """train_end'den önceki hedeflerle OLS kurar, [start, end) hedeflerini tahmin eder."""
    train = target < train_end
    forecast = (target >= start) & (target < end)
    design = np.column_stack((np.ones(train.sum()), features[train]))
    coef = np.linalg.lstsq(design, y[target[train]], rcond=None)[0]
    return np.column_stack((np.ones(forecast.sum()), features[forecast])) @ coef, y[target[forecast]]


def main():
    y = np.loadtxt(ROOT / "ABR_2019.csv", skiprows=1)
    target, variants = design_matrices(y)
    end_of_validation = TRAIN + VALID
    origins = [end_of_validation - FOLD_HOURS * k for k in range(FOLDS, 0, -1)]

    fold_rows, summary = [], {}
    for key, (name, features) in variants.items():
        maes = []
        for fold, origin in enumerate(origins, 1):
            pred, obs = fit_predict(y, target, features, origin, origin, origin + FOLD_HOURS)
            maes.append(np.mean(np.abs(obs - pred)))
            fold_rows.append([key, name, fold, origin + 1, origin + FOLD_HOURS, maes[-1]])
        summary[key] = np.mean(maes)
    selected = min(summary, key=summary.get)
    write_rows("takvim_dogrulama.csv",
               ["varyant", "ad", "kat", "ilk_saat", "son_saat", "MAE"], fold_rows)

    test_rows, errors = [], {}
    for key, (name, features) in variants.items():
        pred, obs = fit_predict(y, target, features, TRAIN, end_of_validation, len(y))
        errors[key] = np.abs(obs - pred)
        mae, rmse, r2 = metrics(obs, pred)
        test_rows.append([key, name, features.shape[1] + 1, summary[key], mae, rmse, r2,
                          "evet" if key == selected else "hayır"])
    for row in test_rows:
        key = row[0]
        if key == "A":
            row += ["", "", ""]
        else:
            diff, stat, p = diebold_mariano(errors["A"], errors[key])
            row += [diff, stat, p]
    write_rows("takvim_test.csv",
               ["varyant", "ad", "parametre_sayisi", "kayan_dogrulama_MAE", "test_MAE", "test_RMSE",
                "test_R2", "dogrulamada_secildi", "A_eksi_varyant_kayip_farki", "DM_istatistigi",
                "p_degeri"], test_rows)

    print(f"Doğrulamada seçilen varyant: {selected} ({variants[selected][0]})")
    for row in test_rows:
        dm = "" if row[0] == "A" else f"  fark={row[8]:+.3f} DM={row[9]:.2f} p={row[10]:.3g}"
        print(f"{row[0]} {row[1]:<32} doğrulama={row[3]:.3f}  test MAE={row[4]:.3f}{dm}")


if __name__ == "__main__":
    main()
