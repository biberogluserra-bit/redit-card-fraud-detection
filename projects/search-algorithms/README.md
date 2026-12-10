# Arama Algoritmaları — Proje 3

Bu proje, kılavuzda istenen UCS, IDS, BDS, A*, SMA* ve RBFS arama algoritmalarını aynı ağırlıklı graf üzerinde çalıştıran bir masaüstü uygulamasıdır.

## Çalıştırma

1. Bilgisayarınızda Python 3.10 veya üzeri kurulu olsun.
2. `Arama_Algoritmalari_Proje.py` dosyasını Python IDLE ile açıp **Run Module (F5)** seçin. Alternatif olarak terminalde `python Arama_Algoritmalari_Proje.py` komutunu çalıştırın.
3. Uygulama açıldığında başlangıç düğümü `S`, hedef düğümü `T` olarak seçilidir.
4. Bir algoritma seçip **Adımları hazırla** düğmesine basın. **Önceki**, **Sonraki** ve **Oynat/Duraklat** kontrolleriyle arama adımlarını izleyin.
5. **Tümünü karşılaştır** düğmesi beş algoritmanın sonuçlarını aynı tabloda gösterir. BDS, kılavuzdaki talep gereği bu toplu tabloda bulunmaz; kendi adım görünümünde çalıştırılabilir.

## Ekrandaki bilgiler

- Graf üzerindeki kenar sayıları geçiş maliyetlerini, `h` değerleri A*, SMA* ve RBFS için kullanılan sezgisel değerleri gösterir.
- Seçilen düğüm turuncu, genişletilen düğüm mavi, bulunan yol yeşil gösterilir.
- Sağ panelde fringe sırası ve seçim ölçütü görünür. IDS ve RBFS için özyinelemeli arama yığını da gösterilir. BDS için başlangıç ve hedef yönlerinin fringe listeleri ayrı gösterilir.
- Tamamlanan arama sonunda bulunan yol, toplam maliyet ve çalışma süresi ekrana yazılır. Çözüm bulunamazsa bu açıkça belirtilir.
- Ölçüm `time.perf_counter()` ile algoritma çalışırken yapılır; adımlar arasındaki görselleştirme beklemesi bu ölçüme dahil değildir.
- Graf, uygulama penceresinin boyutuna göre ölçeklenir; başlangıç ve hedef düğümleri renkli çerçevelerle ayırt edilir.

## BDS hakkında

BDS burada iki yönden çalışan genişlik öncelikli aramadır; önceliği kenar maliyetlerinin toplamı değil, bağlantı sayısıdır. Bu nedenle bulunan yolun maliyeti gösterilir ancak yolun en düşük maliyetli yol olması garanti edilmez. UCS, A*, SMA* ve RBFS maliyet/sezgisel değerlerine göre arama yapar.

## Ortam

Graf ve kenar maliyetleri `Arama_Algoritmalari_Proje.py` dosyasındaki `GRAPH` sözlüğünde; sezgisel değerler `HEURISTIC` sözlüğünde tanımlıdır. Harici Python paketi gerekmez; arayüz Python ile gelen Tkinter kütüphanesini kullanır.
