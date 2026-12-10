"""Kaydedilmiş bölmelerin bağımsız kontrolü; ek paket gerektirmez.

Dosyaları değiştirmez, model eğitmez ve test başarımı hesaplamaz.
"""
from pathlib import Path
from zipfile import ZipFile
from itertools import combinations
import ast
import csv
import struct

PROJE = Path(__file__).resolve().parent

def indeksleri_oku(dosya):
    """Bu projedeki tek boyutlu int64 NPY dizilerini güvenli biçimde oku."""
    sonuc = {}
    with ZipFile(dosya) as arsiv:
        for ad in arsiv.namelist():
            with arsiv.open(ad) as f:
                assert f.read(6) == b'\x93NUMPY', 'Geçersiz dizi dosyası'
                surum = tuple(f.read(2))
                assert surum in [(1, 0), (2, 0), (3, 0)], surum
                bicim = '<H' if surum == (1, 0) else '<I'
                uzunluk = struct.unpack(bicim, f.read(struct.calcsize(bicim)))[0]
                baslik = ast.literal_eval(f.read(uzunluk).decode('utf-8'))
                assert baslik['descr'] == '<i8', baslik
                assert len(baslik['shape']) == 1, baslik
                veri = f.read()
                assert len(veri) == baslik['shape'][0] * 8
                sonuc[Path(ad).stem] = [v[0] for v in struct.iter_unpack('<q', veri)]
    return sonuc


def main():
    print('4. ADIM — VERİ BÖLMELERİ KONTROLÜ')
    print('Veri okunuyor; bu işlem biraz sürebilir...', flush=True)
    grup_sozlugu = {}
    gruplar, etiketler = [], []
    with (PROJE / 'data/creditcard.csv').open(encoding='utf-8-sig', newline='') as f:
        okuyucu = csv.reader(f)
        sutunlar = next(okuyucu)
        konumlar = [sutunlar.index(f'V{i}') for i in range(1, 29)]
        konumlar.append(sutunlar.index('Amount'))
        hedef = sutunlar.index('Class')
        for satir in okuyucu:
            # Pandas grup hash'lerini kullanmadan sayısal girdileri karşılaştır.
            anahtar = tuple(float(satir[i]) for i in konumlar)
            if anahtar not in grup_sozlugu:
                grup_sozlugu[anahtar] = len(grup_sozlugu)
            gruplar.append(grup_sozlugu[anahtar])
            etiketler.append(int(satir[hedef]))
    del grup_sozlugu
    tum_satirlar = set(range(len(etiketler)))

    def kontrol(bolmeler, beklenen):
        kumeler = {}
        grup_kumeleri = {}
        for ad, indeksler in bolmeler.items():
            kume = set(indeksler)
            assert len(kume) == len(indeksler), f'{ad}: yinelenen satır indeksi!'
            assert kume <= tum_satirlar, f'{ad}: geçersiz satır indeksi!'
            kumeler[ad] = kume
            grup_kumeleri[ad] = {gruplar[i] for i in indeksler}
            pozitif = sum(etiketler[i] for i in indeksler)
            print(f'  {ad}: {len(indeksler)} işlem, {pozitif} dolandırıcılık')
            assert 0 < pozitif < len(indeksler), f'{ad}: bir sınıf eksik!'
        for a, b in combinations(bolmeler, 2):
            ortak_satir = len(kumeler[a] & kumeler[b])
            ortak_grup = len(grup_kumeleri[a] & grup_kumeleri[b])
            print(f'  {a} / {b}: ortak satır={ortak_satir}, ortak girdi grubu={ortak_grup}')
            assert ortak_satir == 0 and ortak_grup == 0, 'Bölmeler arasında örtüşme bulundu!'
        assert set().union(*kumeler.values()) == beklenen, 'Satır kapsamı uyuşmuyor!'
        print('  Kapsam: tam. Bölmeler arası kayıt ve girdi grubu örtüşmesi: yok.')

    ana = indeksleri_oku(PROJE / 'results/split_indices.npz')
    assert set(ana) == {'development', 'test'}
    print('\nGELİŞTİRME / SABİT TEST AYRIMI')
    kontrol({'Geliştirme': ana['development'], 'Test': ana['test']}, tum_satirlar)
    gelistirme = set(ana['development'])

    for tohum in [11, 23, 37, 53, 71]:
        print(f'\nGELİŞTİRME TEKRARI — TOHUM {tohum}')
        tekrar = indeksleri_oku(PROJE / f'results/development_split_{tohum}.npz')
        assert set(tekrar) == {'fit', 'calibration', 'validation'}
        assert set().union(*(set(v) for v in tekrar.values())) == gelistirme
        kontrol({
            'Eğitim': tekrar['fit'],
            'İç doğrulama': tekrar['calibration'],
            'Dış doğrulama': tekrar['validation'],
            'Test': ana['test'],
        }, tum_satirlar)

    print('\nSONUÇ: Kaydedilmiş bütün bölme kontrolleri GEÇTİ.')
    print('Bu kontrol aynı kayıt ve aynı 29 girdili grupların ayrımını doğrular.')
    print('Kart/müşteri bağımsızlığını, ön işlem kodunu veya testin geçmişte kaç kez kullanıldığını kanıtlamaz.')


if __name__ == '__main__':
    main()
