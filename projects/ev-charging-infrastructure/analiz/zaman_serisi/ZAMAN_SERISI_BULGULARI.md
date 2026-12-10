# Ek Analiz: Durağanlık, Eşbütünleşme ve ECM

Proje: Türkiye'de EV yaygınlaşması ve şarj altyapısı (VMT25555), Bölüm A
Veri: `aylik_turkiye.csv`, EPDK aylık raporları, Haziran 2023 – Eylül 2026, **n = 40 ay**
Değişkenler: elektrikli araç stoku (`arac`), toplam şarj soketi (`soket`), log hâlleri (`ln_arac`, `ln_soket`)
Analiz tarihi: 7 Aralık 2026. Raporda bölüm 4.9 ve 5.2, sunumda slayt 7 ve Ek 4 bu analize dayanır.

## 0. Kısa sonuç

1. **Durağanlık sonuçları test tanımına göre değişiyor.** Araç stoku ve log serilerde KPSS düzeyde durağanlığı reddediyor. Toplam soket düzeyinde (sabit+trend) ise ne ADF birim kökü (p = 0,43) ne KPSS durağanlığı (0,100 < 0,146) reddediyor; sonuç belirsiz. Bu yüzden r = 0,987 düzey korelasyonu ilişkinin kanıtı sayılamaz; iki trendli seri arasında sahte regresyon riski var.
2. **Bütünleşme derecesi net değil.** Soket sayısının birinci farkı iki testte de durağan. Araç stoku ve log serilerde ise dönem boyunca büyüme hızı düştüğü için birinci farkın durağanlığı deterministik terim ve gecikme seçimine göre değişiyor.
3. **Eşbütünleşme için sağlam kanıt yok (keşifsel sonuç).** EG ve Johansen serilerin I(1) olduğunu varsayar; bu varsayım altında 8 Engle–Granger tanımından yalnız birinde %5'te anlamlılık görüldü (düzey, sabit, soket ~ araç, p = 0,026). Bu sonuç trend eklenince ve yön değişince kayboluyor. Johansen'de de tek bir tanımlama (log, sabit) anlamlı; o da trend eklenince kayboluyor.
4. **ECM'de dengeye dönüş katsayısı beklenen işarette (negatif) ama anlamlı değil** (düzey: −0,037, HAC p = 0,20).
5. **Büyüme oranları arasındaki r = 0,70'in büyük kısmı ortak yavaşlamadan geliyor.** Büyüme oranlarındaki doğrusal trend çıkarılınca r = 0,26. Güven aralıkları ve p-değerleri bağımsız gözlem varsaydığı için otokorelasyonlu aylık serilerde iyimser; betimsel okunmalı.

Akademik okuma: 40 aylık pencere ve dönem boyunca düşen büyüme hızı, bu testlerin gücünü düşürüyor. Sonuç "ilişki yok" değil, **"bu veriyle uzun dönem denge ilişkisi için sağlam istatistiksel kanıt elde edilemedi"** şeklinde yazılmalı.

---

## 1. Neden bu analiz?

Raporun Bölüm A'sı ilişkiyi yalnız düzey Pearson (r = 0,987) ve aylık yüzde değişim Pearson'u (r = 0,695) ile anlatıyor. İki birikimli stok serisi (araç sayısı ve soket sayısı) zorunlu olarak birlikte artar. Bu durumda düzeyde yüksek korelasyon, aralarında gerçek bir bağ olmasa da ortaya çıkar (Granger ve Newbold'un sahte regresyon sorunu). Doğru sıra: önce bütünleşme derecesini belirle, sonra eşbütünleşmeyi test et, eşbütünleşme varsa ECM kur.

## 2. Grafikler

| Dosya | Ne gösteriyor |
|---|---|
| `ciktilar/grafikler/01_endeks_log.png` | Haziran 2023 = 100 endeksi, log eksen. Araç stoku 17,9 kat, soket 8,3 kat arttı. İki ölçek farklı olduğu için çift eksen yerine ortak endeks kullanıldı |
| `02_aylik_buyume.png` | Aylık log büyüme. İki seride de büyüme %15–23'ten %2–3'e düşüyor. Birim kök testlerindeki belirsizliğin kaynağı bu |
| `03_acf_pacf.png` | Düzeyde ACF yavaş sönüyor, PACF 1. gecikmede ~0,9: klasik birim kök görünümü. Δln(araç)'ta ACF hâlâ yavaş sönüyor (büyüme oranındaki trend) |
| `04_esbutunlesme_kalintilari.png` | Uzun dönem regresyon kalıntıları. Kalıntılar uzun dalgalar çiziyor ve sıfıra hızlı dönmüyor; göz ile bakıldığında durağan değil |
| `05_capraz_korelasyon.png` | Trendden arındırılmış büyümeler arası gecikmeli korelasyon (bkz. bölüm 6) |

## 3. Birim kök testleri (`ciktilar/birim_kok_testleri.csv`)

- ADF, H0: birim kök var. Gecikme AIC ile seçildi, üst sınır Schwert kuralı (n = 40 için 9). Duyarlılık için BIC sonucu da tabloda.
- KPSS, H0: durağan. Bant genişliği otomatik. statsmodels KPSS p-değerini 0,01–0,10 aralığında kırptığı için karar istatistik ile %5 kritik değer karşılaştırılarak verildi.
- Düzeyde "sabit+trend", farklarda "sabit" ana tanımdır; diğerleri duyarlılık içindir.

| Seri | Düzey (sabit+trend) | 1. fark (sabit) | 1. fark (sabit+trend) | Karar |
|---|---|---|---|---|
| soket | ADF p = 0,43; KPSS 0,100 < 0,146 (red yok) | ADF p < 0,001; KPSS 0,087 < 0,463 | ADF p < 0,001 | Düzey belirsiz (iki test de reddetmiyor); 1. fark durağan |
| arac | ADF p = 0,79; KPSS 0,222 > 0,146 (red) | ADF-AIC p = 0,32, ADF-BIC p = 0,06; KPSS 0,660 > 0,463 (red) | ADF p = 0,015; KPSS 0,139 < 0,146 | Belirsiz: farkta trend var. I(1)+trendli büyüme ya da I(2) |
| ln_arac | ADF p = 0,91; KPSS red | ADF-AIC p = 0,001 (4 gecikme), ADF-BIC p = 0,29 (0 gecikme); KPSS red | ADF p = 0,012; KPSS 0,152 ≈ 0,146 (sınırda) | Belirsiz |
| ln_soket | ADF p < 0,001 (!); KPSS 0,220 > 0,146 (red) | ADF-AIC p = 0,09, ADF-BIC p = 0,013; KPSS 0,875 > 0,463 (red) | ADF-AIC p = 0,92, ADF-BIC p = 0,017; KPSS red | Çelişkili |

Yorum:
- **Durağanlık sonuçları test tanımına göre değişiyor.** KPSS araç, ln_arac ve ln_soket düzeyinde durağanlığı reddediyor; soket düzeyinde sabit+trend ile reddetmiyor (sabit ile reddediyor). ADF ln_soket'te sabit+trend ile birim kökü reddediyor, KPSS onunla çelişiyor.
- **Farklarda sonuç tanıma bağlı**, çünkü dönem boyunca büyüme hızı düştü; birinci farklar sabit bir ortalama etrafında dalgalanmıyor. Bunun bir yayılım (S-eğrisi) sürecinden kaynaklanıp kaynaklanmadığı test edilmedi.
- ADF'nin AIC ve BIC ile farklı gecikme seçip zıt karara varması (ln_arac 1. fark: p = 0,001 ve 0,29), n = 40'ta testin ne kadar kırılgan olduğunu gösteriyor. Raporda tek bir p-değeri değil, bu duyarlılık gösterilmeli.

## 4. Eşbütünleşme

### 4.1 Engle–Granger (`ciktilar/engle_granger.csv`)

| Ölçek | Model | Sabit | Sabit+trend |
|---|---|---|---|
| log | ln_soket ~ ln_arac | t = −2,90, p = 0,137 | t = −3,22, p = 0,178 |
| log | ln_arac ~ ln_soket | p = 0,235 | p = 0,205 |
| düzey | soket ~ arac | **t = −3,58, p = 0,026** | p = 0,924 |
| düzey | arac ~ soket | p = 0,054 | p = 0,955 |

P-değerleri MacKinnon eşbütünleşme kritik değerlerinden gelir (sıradan ADF tablosundan değil, çünkü kalıntılar tahmin edilmiş parametrelerden üretilir).

### 4.2 Johansen iz testi (`ciktilar/johansen.csv`), sağlamlık kontrolü

| Ölçek | Deterministik | H0: r ≤ 0 | Karar |
|---|---|---|---|
| log | sabit | 25,21 > 15,49 | r = 1 (eşbütünleşme var) |
| log | sabit+trend | 17,35 < 18,40 | Yok |
| düzey | sabit | 7,34 < 15,49 | Yok |
| düzey | sabit+trend | 9,31 < 18,40 | Yok |

### 4.3 Yorum

İki yöntem farklı tanımlarda eşbütünleşme buluyor ve hiçbiri tanım değişikliğine dayanmıyor. Ayrıca 12 tanım denendiğinde birkaçının %5'te anlamlı çıkması tesadüfen de beklenir. Tek anlamlı tanımı seçip "eşbütünleşme bulundu" yazmak tanım avcılığı (specification search) olur. Savunulabilir sonuç: **eşbütünleşme için sağlam kanıt yok; ancak n = 40 ile testlerin gücü düşük, bu yüzden ilişkinin yokluğu da kanıtlanmış değil.**

## 5. Hata düzeltme modeli (`ciktilar/ecm_duzey_soket_arac.csv`)

İki adımlı Engle–Granger ECM, EG'nin anlamlı çıktığı tek tanımlama için kuruldu:

Δsoket_t = c + γ·û_{t−1} + β₀·Δarac_t + β₁·Δarac_{t−1} + φ₁·Δsoket_{t−1} + e_t

| Terim | Katsayı | HAC s.h. | HAC p |
|---|---|---|---|
| sabit | 1057,1 | 257,9 | < 0,001 |
| **ECT (û_{t−1})** | **−0,037** | 0,029 | **0,20** |
| Δarac_t | −0,006 | 0,017 | 0,74 |
| Δarac_{t−1} | −0,002 | 0,014 | 0,87 |
| Δsoket_{t−1} | 0,126 | 0,141 | 0,37 |

n = 38, R² = 0,11. Uzun dönem denklem: soket = 7548 + 0,086·arac (yaklaşık her 1000 araca 86 soket).

Tanı testleri: Ljung–Box(6) p = 0,66 ve Breusch–Godfrey(4) p = 0,44 (otokorelasyon yok); Breusch–Pagan p = 0,35 (değişen varyans yok); **Jarque–Bera p < 0,001 (normallik reddedildi**, 2024 başındaki sıçramalar). Standart hatalar olası değişen varyans ve otokorelasyona karşı Newey–West (HAC) ile verildi. Normallik reddi, 38 gözlemde t testlerinin yaklaşık olduğu anlamına gelir; HAC bunu düzeltmez.

Yorum: Bu model keşifseldir; I(1) varsayımı ve tek bir anlamlı EG tanımlamasına dayanır. γ negatif, yani işaret beklenen yönde, ama anlamlı değil; bu yüzden katsayıdan bir uyum süresi türetilmedi. Kısa dönem araç değişimlerinin soket değişimine etkisi de anlamsız: soket artışı aylık yaklaşık 1000'lik sabit bir hızla ilerliyor ve araç satışlarındaki dalgalanmaya ay ay tepki vermiyor.

Log tanımlamadaki ECM yalnız karşılaştırma için dosyada (`ecm_log_soket_arac_KARSILASTIRMA.csv`): γ = −0,067, p = 0,135. O tanımda EG eşbütünleşme bulmadığı için yorumlanmamalı.

## 6. Büyüme oranları arasındaki korelasyon (`ciktilar/buyume_korelasyonu.csv`)

| Karşılaştırma | n | r | %95 GA (Fisher z) | p | Spearman ρ (p) |
|---|---|---|---|---|---|
| Ham aylık log büyüme | 39 | 0,700 | 0,49 – 0,83 | < 0,001 | 0,66 (< 0,001) |
| Doğrusal trendi çıkarılmış büyüme | 39 | 0,261 | −0,06 – 0,53 | 0,109 | 0,33 (0,041) |

Ham büyüme oranları da trendli (ikisi de düşüyor), bu yüzden r = 0,70 kısmen yine ortak trendi ölçüyor. Fisher z aralıkları ve p-değerleri ayları bağımsız gözlem sayar; aylık büyüme serileri trend çıkarıldıktan sonra da otokorelasyonlu olduğundan bu değerler iyimserdir. Bu yüzden Spearman p = 0,041 dahil hiçbir değer kesin anlamlılık olarak yorumlanmamalı. Sonuç: aylık büyümeler arasında zayıf-orta pozitif bir eş hareket olabilir; güçlü bir kanıt yok.

**Çapraz korelasyon** (`capraz_korelasyon.csv`, k > 0: araç büyümesi k ay önce): bütün gecikmelerde r 0,22 ile 0,43 arasında ve pozitif. En yüksek değerler k = −1 (r = 0,43, p = 0,008) ve k = +3 (r = 0,38, p = 0,02). Bunlar öncelik-sonralık kanıtı değil:
- p-değerleri bağımsız gözlem varsayar ve 7 gecikme aynı anda incelendi; bu değerler betimseldir.
- Bütün gecikmelerin pozitif ve benzer büyüklükte olması, doğrusal trend çıkarmanın düşen büyümeyi tam temizlemediğini düşündürüyor; kalan ortak eğrilik her gecikmede korelasyon üretiyor.

## 7. Rapora eklenebilecek paragraf (kendi cümlelerinle uyarlaman önerilir)

> Düzeyde gözlenen yüksek korelasyonun (r = 0,987) iki trendli seri arasındaki sahte ilişkiden kaynaklanıp kaynaklanmadığını incelemek için durağanlık ve eşbütünleşme analizleri yapılmıştır. ADF ve KPSS sonuçları test tanımına göre değişmiştir. Soket sayısı birinci farkta durağandır; araç stokunda ise aylık büyüme oranı dönem boyunca %20'lerden %3'e gerilediği için birinci farkın durağanlığı deterministik terim ve gecikme seçimine bağlı kalmıştır. I(1) varsayımı altında yapılan keşifsel Engle–Granger testinde sekiz tanımlamanın yalnızca birinde (düzey, sabitli, soket ~ araç; p = 0,026) anlamlılık görülmüş, bu sonuç trend eklendiğinde ve bağımlı değişken değiştirildiğinde korunmamıştır. Johansen testi de tanımlamaya bağlı sonuç vermiştir. Bu tanımlama için kurulan hata düzeltme modelinde dengeye dönüş katsayısı beklenen işarette ancak istatistiksel olarak anlamsızdır (γ = −0,037; HAC p = 0,20). Büyüme oranlarındaki ortak düşüş eğilimi arındırıldığında aylık büyümeler arasındaki korelasyon 0,26'ya inmektedir; otokorelasyon nedeniyle p-değerleri betimsel olarak değerlendirilmiştir. Bu bulgular, 40 aylık gözlem ve dönem boyunca düşen büyüme hızı nedeniyle testlerin gücünün sınırlı olduğu göz önünde bulundurularak, iki seri arasında uzun dönem denge ilişkisi bulunmadığı biçiminde değil, bu veriyle sağlam istatistiksel kanıt elde edilemediği biçiminde yorumlanmalıdır.

## 8. Jürinin sorabileceği sorular

1. **r = 0,987 neden kanıt değil?** Düzeyde durağan olmayan iki seri arasında gerçek ilişki olmasa da yüksek r ve yüksek R² çıkar; t istatistikleri standart dağılmaz.
2. **ADF ile KPSS'yi neden birlikte kullandın?** Sıfır hipotezleri ters. Küçük örneklemde ADF'nin gücü düşük; ikisi aynı sonucu veriyorsa karar daha güvenilir, çelişiyorsa bunu raporlamak gerekir.
3. **Engle–Granger'da neden sıradan ADF kritik değerleri kullanılmaz?** Kalıntılar OLS ile tahmin edilen β'dan geliyor; OLS kalıntı varyansını en küçükleyip kalıntıları durağan göstermeye eğilimli. MacKinnon eşbütünleşme kritik değerleri bunu düzeltir.
4. **EG'de bir tanım anlamlı çıktı, neden "eşbütünleşme var" demedin?** Sonuç trend eklenince ve yön değişince kayboluyor; çok sayıda tanım denendiğinde birinin anlamlı çıkması tesadüfen beklenir.
5. **Engle–Granger'ın Johansen'e göre zayıflığı ne?** Normalizasyona (hangi değişkenin bağımlı olduğuna) duyarlı, tek eşbütünleşme vektörü bulabilir, iki adımlı tahmin ilk adımın hatasını ikinciye taşır.
6. **Testlerin gücü neden düşük?** n = 40 ve dönem kısa. Eşbütünleşme uzun dönem bir kavram; 3,3 yıllık pencerede dengeye dönüş yavaşsa yeterli sapma ve dönüş gözlenemez.
7. **Seriler neden standart I(1) çerçevesine oturmuyor?** Dönem boyunca büyüme hızı düştü: birinci farkların ortalaması sabit değil. Doğrusal ADF bunu ya birim kök ya da trend olarak görür. Bunun bir S-eğrisi olup olmadığını test etmedim.
8. **HAC'i neden kullandın?** Olası değişen varyans ve otokorelasyona karşı tutarlı standart hata için. Normallik sorununu çözmez.
9. **Korelasyon p-değerlerine neden güvenmedin?** Hesap gözlemlerin bağımsız olduğunu varsayar; aylık serilerde otokorelasyon etkin örneklemi küçültür ve p-değerlerini iyimser yapar.
10. **Daha iyisini nasıl yapardın?** Daha uzun seri, yapısal kırılmalı birim kök testleri (Zivot–Andrews), lojistik/Bass yayılım modeli, il düzeyinde panel veri (panel eşbütünleşme daha yüksek güç verir).

## 9. Sınırlılıklar

- Birim kök ve eşbütünleşme testleri asimptotik veya yanıt-yüzeyi kritik değerlerine dayanıyor; n = 40 bu yaklaşımların sınırında.
- Yapısal kırılma testi yapılmadı. 2024 başındaki soket sıçraması ve teşvik/vergi değişiklikleri kırılma yaratmış olabilir.
- Mevsimsellik ayrıca modellenmedi; 40 ay, 12 aylık mevsimselliği güvenilir tahmin etmek için yetersiz.
- Araç stoku EPDK raporlarından alındı (asıl kaynak TÜİK); araç türü kapsamı veri sözlüğünde "kesinleşmedi" olarak not edilmiş.
- Hiçbir bulgu nedensellik iddiası taşımıyor.

## 10. Çalıştırma (Windows)

Proje klasöründe, ONCE_OKU.txt'deki .venv kurulduktan sonra:

```
.venv\Scripts\python -m pip install -r zaman_serisi\requirements_ek.txt
.venv\Scripts\python zaman_serisi\zaman_serisi_analizi.py
```

Betik veriyi `analiz_verisi/aylik_turkiye.csv` dosyasından okur ve çıktıları `zaman_serisi/ciktilar/` klasörüne yazar. Başka yol için `--veri` ve `--cikti` seçenekleri var. Hash kontrolü veya mutlak yol kullanmaz.

Test durumu: Linux'ta Python 3.13, statsmodels 0.15.0, pandas 3.0, numpy 2.5 ile baştan sona çalıştırıldı (çıktı: `ciktilar/konsol_ciktisi.txt`). Windows'ta çalıştırılmadı. statsmodels 0.14 ile küçük sayısal farklar olabilir.
