# Valahia Üniversitesi ABR binasında elektrik tüketiminin tahmini

Sevim Serra Biberoğlu · Uygulamalı Yapay Zekâ Final Projesi

## Sunum

ABR_Enerji_Tahmini_Sunum.pptx yüz yüze teslim için 13 slaytlık sunumdur. Her slaydın konuşma metni PowerPoint'te slaytın altındaki Notlar bölümündedir.

## Gösterim

ZIP dosyasını bir klasöre çıkartın. ABR_Enerji_Tahmini.html dosyasını tarayıcıda açın. Arayüz mevcut sonuçlarla çevrimdışı çalışır. İlk test gününün 8. saatinde modeli değiştirerek gerçek tüketimi ve tahminleri karşılaştırabilirsiniz.

## Deneyi baştan çalıştırma

Python 3.12 ve Node.js kurulu olmalı. Klasörde bir terminal açın. Windows üzerinde Python için aşağıdaki komutlarda py -3.12 de kullanılabilir.

    python -m pip install -r requirements.txt
    python deneyi_calistir.py
    python istatistik_analizi.py
    python takvim_deneyi.py

deneyi_calistir.py ham ABR_2019.csv dosyasından dört model ve önceki saat referansını çalıştırır. NumPy LSTM ve en küçük kareler tahmini için, Node.js özgün ağaç algoritmaları için kullanılır. Node için ek paket kurulumu gerekmez. istatistik_analizi.py, deneyi_calistir.py çıktısını okuduğu için ondan sonra çalıştırılmalıdır. Referans çalışma ortamı sonuclar/ortam.txt dosyasında kayıtlıdır.

## Kurulumu doğrulama

Windows'ta en kolay yol KONTROL_ET.bat dosyasına çift tıklamaktır (Python 3.12 ve Node.js kurulu olmalı). Komut satırından ise:

    python windows_kontrol.py

Betik sürümleri kontrol eder, teslim edilen sonuçları sonuclar_teslim klasörüne yedekler, dört betiği sırayla çalıştırır, yeni CSV dosyalarını yedekle karşılaştırır ve sonucu kontrol_raporu.txt dosyasına yazar.

## Deney ve sonuç dosyaları

1–6120. saatler eğitim, 6121–7440 doğrulama, 7441–8760 test içindir. Her tahmin bir sonraki saate aittir. Yalnız geçmiş ölçümler girdidir. Ağaç modelleri ilk 168 saati gecikmeler için kullanır. Nihai modeller doğrulamada belirlenen ayarlarla çalışır.

- deneyi_calistir.py veri bölmesini, AR(24), yani ARIMA(24,0,0), katsayılarını, önceki saat kuralını, diğer modellerin çağrısını ve değerlendirmeyi içerir.
- trees.cjs Random Forest ve gradyan artırmalı ağaçların histogram tabanlı özel uygulamasını içerir. Gradyan artırma, XGBoost kütüphanesi değil, onun L2 düzenlileştirmeli yaprak formülünü izleyen sadeleştirilmiş bir uygulamadır.
- lstm.py NumPy ile LSTM ileri geçişini, gradyanları ve Adam eğitimini içerir.
- sonuclar/tahminler.csv her doğrulama ve test saati için gerçek tüketimi ve her çalıştırmanın tahminini verir. Sütun adlarındaki 11, 22, 33, 44, 55 tohum numaralarıdır. 0 deterministik yöntemi gösterir.
- sonuclar/ozet.csv iki dönem için MAE, RMSE ve R² değerlerini içerir. Stokastik modellerde her ölçüt beş ayrı çalıştırmanın aritmetik ortalamasıdır.
- sonuclar/tekrarlar.csv her model ve tohumun hata ölçülerini ve eğitim ile iki dönemlik tahminin toplam süresini verir. Aynı çalıştırmanın süresi iki dönem satırında da yer alır, yalnızca bir kez sayılır.
- istatistik_analizi.py eğitim serisine ADF ve KPSS durağanlık testlerini, AR(24) eğitim artıklarına Ljung–Box testini (tahmin edilen 24 katsayı için model_df=24; 48 ve 168 gecikme), test dönemine Diebold–Mariano karşılaştırmasını uygular ve rapordaki beş şekli üretir.
- sonuclar/tani_testleri.csv ADF, KPSS ve Ljung–Box sonuçlarını içerir.
- sonuclar/dm_testi.csv AR(24) ile diğer yöntemlerin mutlak hata farkını, DM istatistiğini ve p değerini verir. Hata farklarındaki otokorelasyon için 24 gecikmeli Newey–West varyansı kullanılır.
- takvim_deneyi.py ek deneyi çalıştırır: AR(24) modeline (A) kayıt sırasından hesaplanan günlük/haftalık döngü konumu (B), 168 saatlik konum (C) veya 168. gecikme (D) eklenir. Seçim yalnız ilk 7.440 saati kullanan 8 katlı kayan köken doğrulamasıyla yapılır; test sonuçları karşılaştırma için ayrıca verilir.
- sonuclar/takvim_dogrulama.csv her varyant ve katın MAE değerini, sonuclar/takvim_test.csv doğrulama ortalamasını, test ölçütlerini ve A'ya karşı Diebold–Mariano sonucunu içerir.
- sekiller/ klasörü rapordaki Şekil 1–5'in PNG dosyalarını içerir.
- sonuclar/gunluk_hata.csv her test gününde AR(24) ve önceki saat referansının hatasını gösterir.

Hazır HTML gösterimi teslim anındaki tahminleri içerir. Deneyi yeniden çalıştırmak CSV dosyalarını ve HTML içindeki tahmin ve ölçütleri yeniler. Açık tarayıcı sekmesini yenileyerek sonuçları görebilirsiniz. Grafikteki LSTM ve Random Forest çizgileri beş ayrı tahminin saatlik ortalamasıdır. Sayısal tablo her çalıştırmanın kendi hatasını ölçüp bu sonuçları ortalar.

## Doğrulama ayarlarını karşılaştırma

    python dogrulama.py

Bu komut ilk 7.440 saati okur. Referans, ARIMA adayları ve iki ağaç yöntemi için on ayarın doğrulama MAE değerini sonuclar/dogrulama_aramasi.csv dosyasına yazar. RF için aynı beş tohum kullanılır. LSTM ayarları sabittir.

## Veri kaynağı

Dorin Let (2022), University campus buildings electrical and thermal demand and generation, Zenodo. https://doi.org/10.5281/zenodo.7371390

ABR_2019.csv, arşivdeki UVTgv_elec_demand_building_ABR_2019.csv dosyasının aynı baytları taşıyan kısa adlı kopyasıdır. Tüketim kWh cinsindendir. Tarih-saat sütunu bulunmadığından saat ve gün etiketleri kayıt sırasını gösterir. Yapay zekâ desteği raporun araç kullanımı beyanında açıklanmıştır.
