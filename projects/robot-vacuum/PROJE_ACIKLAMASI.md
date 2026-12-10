# Hedef Tabanlı Robot Süpürge Ajanı

## Amaç ve kapsam
Kullanıcı tarafından belirlenen sayıdaki odanın tamamını temizlemek. Python standart kütüphanesi ve Tkinter kullanılır. Harici paket yoktur. Uygulama tek robot içerir; görsel arayüz, adım adım izleme ve dışa aktarılabilir işlem kayıtları sunar.

## Ortam modeli
- Oda sayısı kullanıcı girdisidir (1–400). Sabit bir oda sayısı koda gömülmez. 400 sınırı bu arayüzün kapasite tercihidir.
- Sütun sayısı ceil(sqrt(n)) ile hesaplanır; odalar satır sırasıyla yerleştirilir. Son satırda eksik kalan hücreler ortamın parçası değildir.
- Her oda temiz veya kirlidir. Başlangıç türü kullanıcı tarafından seçilir. Rastgelelik tohumu aynı deneyi yeniden üretmeyi sağlar.
- Robot ilk odadan başlar. Ortam tam gözlemlenebilir, deterministik geçişli ve çalışma sırasında statiktir. Başlangıç rastgeledir; eylem sonuçları rastgele değildir.
- Ajan konumunu ve tüm odaların durumlarını bilir. Temizlikten sonra tekrar kirlenme yoktur. Başlangıç düzenlemesi çalışma başlamadan yapılabilir.

## Ajan neden hedef tabanlıdır?
Hedef testi: hiçbir odanın kirli olmaması. Ajan mevcut ortamdan bir alt hedef (en yakın kirli oda) seçer, geçiş modelini kullanarak BFS ile hareket planı oluşturur ve planı uygular. Bu, yalnızca 'hep sağa git' kuralının yerine ortam durumuna bağlı yol planlaması getirir.

İşleyiş:
1. Bütün odalar temizse dur.
2. Bulunulan oda kirliyse otomatik temizle.
3. Kirli oda için mevcut hareket planı yoksa BFS ile plan oluştur.
4. Planın sıradaki hareketini uygula; durumu ve eylemi kaydet.
5. Hedef testiyle devam et.

BFS (genişlik öncelikli arama), odaları uzaklık sırasıyla araştırır. Tüm hareketlerin maliyeti 1 olduğu için seçilen kirli odaya en kısa yolu bulur. Birden fazla eşit uzaklıkta kirli oda varsa komşu sırası yukarı, aşağı, sağ, sol kullanılır. Arama gerçek ortamı değiştirmez; plan yürütülünce robot hareket eder.

Bu yaklaşım BÜTÜN TUR için minimum toplam hareket garantisi vermez. En yakın kirli odaya yerel olarak en kısa yol seçilir. Ajan utility-based olarak tanımlanmaz; fayda fonksiyonu kullanılmaz. Her planlama O(n) zaman ve O(n) bellek kullanır; toplam maliyet kirli oda sayısına da bağlıdır. Tam durum kayıtları ayrıca bellek tüketir.

## Hareket ve temizlik varsayımı
Yönergede dört temel hareket belirtilmiş, temizlik işleminin ayrı bir eylem olup olmadığı açıklanmamıştır. Bu uygulamada hareket kümesi YUKARI, AŞAĞI, SAĞ, SOL'dur. Kirli odada temizlik otomatik bir ortam güncellemesidir; görünür olması için ayrı animasyon adımında gösterilir ve 'OTOMATİK TEMİZLİK' olarak kaydedilir. Bu, beşinci bir yön/hareket değildir. Temizlik ve hareket sayaçları ayrıdır. Başlangıç odası da kirliyse otomatik temizlenir.

## Performans ölçümleri
- Hareket sayısı: komşu odaya geçişlerin sayısı (birincil metrik).
- Temizlenen oda sayısı ve kalan kirli oda sayısı.
- Toplam işlem: hareket + otomatik temizlik sayısı.
- Planlama süresi: yalnızca BFS hesaplamalarında geçen toplam gerçek süre (JSON özetinde). Donanım ve sistem yüküne bağlıdır; animasyon gecikmesini içermez.

Minimum süre başarısı iddia edilmez. Başlangıç düzeni farklı olduğunda ham hareket sayıları doğrudan eşdeğer görevleri temsil etmez; karşılaştırmada aynı tohum ve ayarlar kullanılmalıdır.

## Durum sayısı açıklaması
Yönergedeki 4 × n × 2 hesabı JSON özetinde aynen raporlanır. Ancak bu hesap hareket sayısını içerir; tüm ortamın standart durum uzayı sayımı değildir.

Durum s = (robot konumu, tüm odaların temiz/kirli vektörü) olarak tanımlanırsa, n olası konum ve 2^n temizlik kombinasyonu nedeniyle teorik durum uzayı n × 2^n olur. Hareketler durumun bileşeni değil geçiş etiketidir. İki hesap ayrı adlarla JSON özetinde bulunur. Örneğin n=5 için yönerge hesabı 40, tam ortam durum uzayı 160'tır. Bunlar tek koşuda ziyaret edilen durum sayısı değildir. BFS tam üstel durum uzayını oluşturmaz; oda bağlantıları üzerinde arar.

## Log ve durum geçişleri
Her kayıtta sıra, eylem, önceki durum, sonraki durum, hedef oda ve açıklama bulunur. Durum kaydı robot konumunu ve bütün odaların temizlik vektörünü içerir. Başlangıç ve kullanıcı düzenlemeleri de kaydedilir. Ekran kısa açıklama gösterir; JSON/CSV tüm geçişleri içerir. JSON ayrıca performans özetini içerir. Kayıt devam ederken dışa aktarılırsa o ana kadarki veriler kaydedilir.

Look-up table zorunlu değildir; kullanılmamıştır. Oda sayısı değişebildiği ve tam ortam kombinasyonları üstel arttığı için bütün algı geçmişlerine karşılık gelen eylemleri önceden tabloya doldurmak yerine çalışma anında planlama tercih edilmiştir.

## Timer
Yeniden kirletme timer'ı isteğe bağlı olduğu için eklenmemiştir. Tkinter after yalnızca animasyon zamanlaması içindir; çevreyi kirletmez. Böylece 'bütün odaları temizle ve dur' hedefi kararlıdır.

## Dosyalar
- robot_supurge.py: ortam, hedef tabanlı ajan, arayüz ve dışa aktarım.
- BASLAT.bat: Windows başlatıcısı.
- test_robot.py: otomatik mantık testleri.
- ornek_kayit.json: 12 oda / tohum 42 koşusunun üretilmiş kaydı.
- ONCE_BENI_OKU.txt: çalıştırma ve teslim yönergeleri.
- KODU_ANLAMA.txt: kodu açıklamak için kısa çalışma notları.

## Doğrulama ve sınırlar
6 otomatik test grubu geçmiştir. 1–7 oda için tüm temiz/kirli kombinasyonları ve tüm başlangıç konumları; 400 odaya kadar örnekler; dört yön; satır sonundan yanlış geçiş olmaması; BFS yol uzunluğu; tamamen temiz başlangıç; geçersiz oda sayıları; tekrarlanabilirlik; JSON/CSV kaydı kontrol edilmiştir.

Hazırlama ortamında grafik ekranı bulunmadığı için Tkinter penceresinin görsel davranışı burada denenememiştir. Teslim öncesinde Windows bilgisayarda Başlat, Duraklat, Tek adım, Yeni ortam ve kayıt kaydetme işlemleri denenmelidir. Testler Windows Python 3.15 üzerinde çalıştırılmış olarak sunulmaz; Python 3 standart sözdizimi kullanılmıştır.
