# Ne Pişirsem? • Adım 4

## Yerel çalışma

Adım 3 projesinin kök klasöründe indirilen ZIP dosyası Python ile çalıştırılır.
ZIP dosyasını açmak gerekmez. Windows ve Git Bash için örnek komutlar aşağıdadır.

```bash
cd ~/ne-pisirsem
uv run python "$HOME/Downloads/ne_pisirsem_adim4.zip"
uv run python manage.py runserver
```

[Siteyi aç](http://127.0.0.1:8000/). Sunucuyu durdurmak için Ctrl + C kullanılır.
İkinci ve sonraki açılışlarda yalnızca proje klasörüne geçip son komutu çalıştır.
Kurulum yeni veritabanı tablosu oluşturmaz. Var olan Django yönetim panelini korur.

## Mimari ve dosyalar

Django MVT modelinde model veriyi, view isteğin işlenmesini, template görünümü üstlenir.
Örneğin bir tarif kartına basıldığında tarayıcı /tarif/1/ gibi bir adresi açar.
Django URL yönlendiricisi bu isteği detail fonksiyonuna iletir. Fonksiyon tarifin
malzeme satırlarını, adımlarını ve ekipmanını sorgular. detail.html bu verileri gösterir.

| Dosya | Görev |
| --- | --- |
| config/urls.py ve recipes/urls.py | İstekleri doğru fonksiyona iletir. |
| recipes/views.py | Tarifleri, tekil tarifi ve menüleri veritabanından okur. |
| recipes/presentation.py | Kapak yolunu, kategori simgelerini ve başlangıç sırasını belirler. |
| templates/recipes/base.html | Ortak üst menü ve alt bilgiyi içerir. |
| templates/recipes/card.html | Aynı tarif kartını liste ve detay sayfalarında paylaşır. |
| static/js/mutfak.js | Arama, kategori seçimi, filtre ve sıralamayı tarayıcıda uygular. |
| static/css/mutfak.css | Masaüstü, telefon ve yazıcı görünümlerini düzenler. |
| static/kaynaklar.html | 56 fotoğraf için yazar, kaynak ve lisans bağlantılarını listeler. |
| tests/test_pages.py | Yedi sayfa ve katalog kontrolü içerir. |

## Kısa gösterim

1. Ana sayfada nohut, salatalık ve yoğurt yazmak yerine **nohut salatalık yoğurt** ara.
2. Yoğurtlu nohut salatasını aç. Gereken malzemeleri işaretle. İşaretler bu sayfaya özeldir.
3. Geri dön. Filtrele penceresinde ocaksız ve en fazla 10 dakika seçeneklerini uygula.
4. Menüler bölümünde Ocaksız nohut menüsünü açarak iki tarifin malzemelerini karşılaştır.
5. Öğrenci İşi bölümünde En ucuz sıralamasını seç. Maliyetler porsiyon başına tahmini verilerdir.

Gezinme misafirlere açıktır. Bu adım üyelik, favoriler ve akıllı öneri puanlaması içermez.
Arama, başlık ve malzeme adlarında tüm sözcükleri arar. Ekipman uygunluğu veya eksik
malzemeler için henüz puan üretmez. Önerilen sıralaması başlangıçta seçilmiş bir vitrindir.

## Fotoğraflar

Kapaklar yerel statik dosyalardır. Görüntüler sunum amaçlıdır ve tariften farklılık
gösterebilir. Fotoğraf lisansları ve bağlantıları static/kaynaklar.html içinde tutulur.
DM Sans ve Fraunces yazı tiplerinin lisans dosyaları static/fonts klasöründedir.
Bu kaynak dosyalarını teslim paketinde koru. Fotoğraflara erişmek için bağlantı gerekmez.
Kaynak sitelerini açmak için internet bağlantısı gerekir.
