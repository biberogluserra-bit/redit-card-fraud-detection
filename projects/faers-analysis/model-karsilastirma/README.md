# Semaglutid bildirimlerinde model karşılaştırması

Deney, FAERS bildirimlerinde kaydedilmiş ciddiyet etiketini sınıflandırır. Model karşılaştırmaları, kat bazında çapraz doğrulama sonuçları ve toplu özellik önemleri `sonuclar/` klasöründedir.

Hazırlanmış araştırma verisine erişimin varsa bağımlılıkları `python -m pip install -r requirements.txt` ile kur. Deneyi `python deney_yenile.py --data semaglutide_FAERS_cleaned.csv --out sonuclar` komutuyla çalıştır. Doğrulama betiği, bu komutla yerel olarak üretilen satır düzeyindeki dosyaları ve modelleri kullanır.
