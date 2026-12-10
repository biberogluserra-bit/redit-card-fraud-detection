"""Kayıtlı geliştirme sonuçlarının aritmetik denetimi; ek paket gerekmez.
Model çalıştırmaz, test dosyasını okumaz ve hiçbir dosyayı değiştirmez.
"""
from pathlib import Path
from collections import Counter
import csv
import math
import statistics

PROJE = Path(__file__).resolve().parent

MODELLER = ['LR_base', 'LR_weighted', 'LR_SMOTE_0.10',
            'LR_RUS_0.10', 'LR_threshold_F1', 'RF_balanced']
TOHUMLAR = [11, 23, 37, 53, 71]


def oku(ad):
    with (PROJE / 'results' / ad).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def esit(a, b, aciklama, tolerans=1e-10):
    assert math.isfinite(a) and math.isfinite(b), aciklama + ': geçersiz sayı'
    assert abs(a-b) <= tolerans, f'{aciklama}: hesaplanan={a}, kaydedilen={b}'


def main():
    print('5. ADIM — GELİŞTİRME SONUÇLARININ HESAP KONTROLÜ')
    ham = oku('cv_repeated_results.csv')
    ozet = oku('cv_summary.csv')
    anahtarlar = Counter((r['model'], int(r['seed'])) for r in ham)
    beklenen = {(m, s) for m in MODELLER for s in TOHUMLAR}
    assert set(anahtarlar) == beklenen and all(n == 1 for n in anahtarlar.values())
    assert len(ozet) == 6 and {r['model'] for r in ozet} == set(MODELLER)
    print('Kayıt sayısı: 30. Altı yöntemin her birinde beş farklı tohum var.')

    for r in ham:
        ad = f"{r['model']} / tohum {r['seed']}"
        tp, fp, fn, tn = [int(r[k]) for k in ['tp', 'fp', 'fn', 'tn']]
        assert min(tp, fp, fn, tn) >= 0, ad
        assert tp+fp+fn+tn == int(r['validation_n']), ad + ': toplam işlem sayısı'
        assert tp+fn == int(r['validation_frauds']), ad + ': dolandırıcılık sayısı'
        p = tp/(tp+fp) if tp+fp else 0
        recall = tp/(tp+fn) if tp+fn else 0
        f1 = 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0
        for k, v in [('precision', p), ('recall', recall), ('f1', f1),
                     ('illustrative_cost', fp+10*fn)]:
            esit(v, float(r[k]), ad + ' / ' + k)
        for k in ['ap', 'roc_auc', 'precision', 'recall', 'f1', 'threshold']:
            assert math.isfinite(float(r[k])) and 0 <= float(r[k]) <= 1, ad + ' / ' + k
    print('30 satırda kesinlik, duyarlılık, F1 ve varsayımsal maliyet hesapları doğru.')

    for seed in TOHUMLAR:
        records = [r for r in ham if int(r['seed']) == seed]
        for k in ['train_n', 'calibration_n', 'validation_n', 'validation_frauds']:
            assert len({r[k] for r in records}) == 1, f'{seed}: yöntemler arası {k} farkı'
        base = next(r for r in records if r['model'] == 'LR_base')
        tuned = next(r for r in records if r['model'] == 'LR_threshold_F1')
        for k in ['ap', 'roc_auc']:
            esit(float(base[k]), float(tuned[k]), f'{seed}: temel/eşik LR {k}')
    print('Her tohumda yöntemlerin kayıtlı bölme büyüklükleri tutarlı.')
    print('Temel LR ile eşik seçilmiş LR için AP ve ROC-AUC aynı.')

    print('\nAP ORTALAMASI ± ÖRNEKLEM STANDART SAPMASI')
    sonuclar = []
    for m in MODELLER:
        records = [r for r in ham if r['model'] == m]
        kayit = next(r for r in ozet if r['model'] == m)
        for k in ['ap', 'roc_auc', 'precision', 'recall', 'f1', 'illustrative_cost']:
            degerler = [float(r[k]) for r in records]
            for ek, hesap in [('mean', statistics.mean(degerler)),
                              ('std', statistics.stdev(degerler))]:
                # Özet dosyası altı ondalık basamağa yuvarlanmış.
                esit(hesap, float(kayit[k+'_'+ek]), m+' / '+k+'_'+ek, 0.00000051)
        ap = [float(r['ap']) for r in records]
        f1 = statistics.mean(float(r['f1']) for r in records)
        sonuclar.append((statistics.mean(ap), f1, m, statistics.stdev(ap)))
    for ap, f1, m, std in sorted(sonuclar, reverse=True):
        print(f'{m}: {ap:.6f} ± {std:.6f}')
    print('\nKayıtlı geliştirme ölçümlerine göre seçilen yöntem:', max(sonuclar)[2])
    print('SONUÇ: Aritmetik ve özet tablo kontrolleri GEÇTİ.')
    print('Sınır: AP ve ROC-AUC ham tahminlerden yeniden hesaplanmadı.')
    print('Burada bu iki ölçütün kayıtlı değerlerinin ortalama ve standart sapması kontrol edildi.')


if __name__ == '__main__':
    main()
