# Kitap Kayıt Otomasyonu

Python (`tkinter` + `sqlite3`) ile yazılmış, ek bağımlılık gerektirmeyen basit bir masaüstü kitap kayıt uygulaması.

> Orijinal proje: `eneshazr/Kitap-Kayit-Otomasyonu` (`yazilimfuryasi.com` / `@yazilimfuryasi`). Bu fork, orijinal `baglan.sql` şemasıyla tam uyumluluğu koruyarak güvenlik/hata düzeltmeleri ve pratik kullanım iyileştirmeleri içerir.

## Çalıştırma

Python 3.10+ ile ek paket kurmadan doğrudan çalışır:

```bash
python main.py
```

Veriler uygulama klasöründeki `baglan.sql` SQLite dosyasında saklanır (eski sürümden kalan veritabanınız varsa doğrudan açılır).

## Yapılan İyileştirmeler

- **SQL injection ve tırnak hatası düzeltildi:** Tüm sorgular parametreli (`?`) hale getirildi (`O'Reilly`, `Gulliver's Travels` gibi başlıklar artık hata vermiyor).
- **Tablo şeması ve ilk açılış:** Veritabanı açılışta otomatik oluşturuluyor; düzenleme ekranındaki hatalı `CREATE TABLE` sorgusu temizlendi.
- **Alan doğrulama:** Boş kitap adı ve geçersiz sayısal değerler kontrol ediliyor; `Yayın Yılı` üst sınırı `2021` yerine otomatik güncel yıl, `Sayfa Sayısı` sınırı `999` yerine `20.000`.
- **Anlık arama ve sıralama:** Kitap adı, yazar ve yayınevine göre yazdıkça filtreleme; sütun başlıklarına tıklayarak artan/azalan (sayısal ve alfabetik) sıralama.
- **CSV dışa aktarma:** Excel'de Türkçe karakter sorunu çıkarmayan (`utf-8-sig`, `;` ayraçlı) dışa aktarım.
- **Arayüz & çapraz platform:** Boyutlandırılabilir `ttk` pencere düzeni, çift tıklama ve macOS/Windows/Linux sağ tık desteği (`<Button-2>` / `<Button-3>`), düzenleme/silme sonrası otomatik tablo yenileme, okunaklı panoya kopyalama ve toplam kitap/sayfa özeti.
- **Küçük düzeltmeler:** Çift sekme açan kaynak bağlantısı hatası giderildi ve kapanışta SQLite bağlantısı düzgün kapatılıyor.

## Ekran Görüntüleri (Orijinal Sürüm)

### Kitap Ekleme | Add book

![kayıt](https://user-images.githubusercontent.com/84662757/119268601-670d2700-bbfc-11eb-8919-befbb7a42961.png)

### Kitapları Listele | List Books

![liste](https://user-images.githubusercontent.com/84662757/119268603-683e5400-bbfc-11eb-8f80-b47e908433a8.png)

### Düzenle

![duzenle](https://user-images.githubusercontent.com/84662757/119268622-7c825100-bbfc-11eb-9895-ee54f7b8b664.png)
