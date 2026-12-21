# Adım 9 · Alışverişten pişirmeye

Bu güncelleme Adım 8’in üzerine kurulur. Yeni Python paketi veya veritabanı değişikliği gerektirmez. Dört özelliği de misafir olarak kullanabilirsin.

## Windows ve Git Bash ile kurulum

Çalışan sunucuyu Ctrl+C ile durdur. İndirilenler klasöründeki ZIP dosyasını açmadan çalıştır.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim9.zip" &&
uv run python manage.py runserver
```

Kurucu, güncelleyeceği dosyaları önceki sürümle karşılaştırır. Farklı içerik varsa dosya adlarını bildirip durur. Eski sürümler proje içindeki `.adim9-yedek` dizinine alınır. Django kontrolleri ya da testler başarısız olursa bu kurulumun yaptığı dosya değişiklikleri geri alınır. Kurulum başarılı olduğunda terminalde `ADIM 9 TAMAM` görünür.

## Dört kısa deneme

Aşağıdaki değerler başlangıçtaki örnek tarifler içindir. Tarif eklediğinde, silindiğinde veya maliyetler değiştiğinde sonuçlar değişebilir.

1. [Öğrenci İşi](http://127.0.0.1:8000/ogrenci-isi/) sayfasında **Filtrele** düğmesine bas. Porsiyon başına 20 ₺, süre için en fazla 10 dakika seç. Dört tarif kalır. Virgüllü tutar girebilirsin. Bütçe sınırı seçilince fiyatı bilinmeyen tarifler gizlenir. Aynı filtre Keşfet sayfasında da vardır.
2. [Menüler](http://127.0.0.1:8000/menuler/) sayfasında **Ocaksız nohut menüsü** ile başla. İki öğün birlikte 53 ₺, 2 porsiyon ve 13 dakikadır. **Alışveriş listesi** içinde iki tarife gereken nohut tek satırda 1,5 su bardağı olarak görünür. Evdeki nohudu işaretle. **Kalanları kopyala** ile kalan üç temel malzemeyi bir metin alanına yapıştır. İsteğe bağlı malzemeleri ayrıca açabilirsin. Pano izni verilmezse listeden elle kopyalayabilirsin.
3. [Menemen’i ara](http://127.0.0.1:8000/?q=Menemen#tarifler) ve tarife gir. **Malzemeler** altında kişi sayısını 2’den 4’e çıkar. 3 yumurta 6, 2 domates 4 olur. Tahmini toplam 29 × 4 = 116 ₺ olur. **Sıfırla** özgün porsiyona döner. Bu işlem tarifi kayıtta değiştirmez.
4. **Nasıl yapılır?** bölümünde **Pişirmeye başla** düğmesine bas. İkinci adımda **3 dk seç** kısayolunu dene. Kısa bir gösterim için 0 dakika ve 5 saniye yazıp **Başlat** düğmesine bas. Bir adım ilerle ve pencereyi kapat. Küçük sayaca tıklayarak aynı adıma dön. Süre dolunca görsel uyarı, tarayıcı izin veriyorsa sesli uyarı gelir.

## Hesapların kapsamı

- Fiyatlar tariflere girilen tahminlerdir. Her tarifin porsiyon başına maliyeti tarifin porsiyon sayısı ile çarpılır. Menü toplamı bu tutarların toplamıdır. Bir fiyat eksikse toplam bilinmiyor olarak gösterilir. Süreler arka arkaya pişirme varsayımıyla toplanır.
- Alışveriş listesi, iki tarifin kayıtlı porsiyonlarına göre hazırlanır. Bir kutuyu işaretlemek kopyalanacak listeyi değiştirir. Maliyet tahmini sabit kalır. Tek bir malzemenin market fiyatı veritabanında tutulmaz.
- Birimler uyumlu olduğunda miktarlar birleştirilir. 500 g ve 0,5 kg toplamı 1000 g olur. Dilim ve gram birlikte yazılır. “Biraz” veya “2-3 adet” gibi yaklaşık ölçüler değiştirilmeden **Özgün ölçü** olarak işaretlenir. Porsiyon değişince hazırlama süreleri ve tarifin açıklama metni değişmez.
- Pişirme modu ve alışveriş seçimleri tarayıcıda açık olan sayfaya aittir. Sayaç çalışırken aynı tarif sekmesini açık tut ve sayfayı yenileme. Arka planda veya cihaz uyurken bildirim gecikebilir.

## Yazılım mimarisi

Django’nun Model–View–Template yapısında `recipes/views.py` isteği alır, modeli okur ve yanıt üretir. Şablonlar sonucu gösterir. Ölçü ve menü hesapları ayrı servislerde yer alır. Böylece HTML ve JSON aynı hesap kodunu kullanabilir.

| Dosya veya dizin | Sorumluluk |
| --- | --- |
| `recipes/quantities.py` | Kesirleri Fraction ile hesaplar. Tutarlar veritabanından Decimal olarak gelir. |
| `student/services.py` | Bir menünün öğünlerini toplar. Malzemeleri kimliğe ve isteğe bağlı olma durumuna göre gruplar. |
| `recipes/urls.py`, `recipes/views.py` | Kişi sayısını doğrular. `GET /tarif/<id>/olcu/?kisi=4` ile hesaplanmış miktarları ve maliyeti JSON olarak döndürür. Menü verilerini önceden yükler. |
| `templates/recipes/`, `templates/student/shopping.html` | Tarif, porsiyon, pişirme ve liste bileşenlerini oluşturur. |
| `static/js/mutfak.js`, `static/js/porsiyon.js` | Bütçeyi kuruş cinsinden karşılaştırır. Porsiyon değiştiğinde sayfayı yenilemeden yeni miktarları alır. |
| `static/js/alisveris.js`, `static/js/pisirme.js` | Listedeki eksikleri kopyalar. Pişirme adımlarını ve sayacın bekleme, çalışma, duraklama ve bitiş durumlarını yönetir. |
| `static/css/planlama.css` | Yeni bileşenlerin masaüstü, telefon ve yazdırma görünümünü düzenler. |
| `tests/test_planning.py` | Ölçüleri, örnek tarifleri, hatalı girişleri, fiyatları ve menü sorgu sayısını sınar. |

## Tekrar test etmek için

```bash
cd ~/ne-pisirsem &&
uv run python manage.py test tests.test_planning &&
uv run python manage.py test tests
```

Testler ayrı bir test veritabanı kullanır. Tarayıcıdaki düğmeleri denemek için yukarıdaki dört örneği uygula.
