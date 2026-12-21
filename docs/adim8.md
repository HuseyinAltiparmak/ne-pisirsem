# Adım 8 • Yorumlar, tüyolar ve favoriler

## Kurulum

Adım 7 kurulu projede açık sunucuyu Ctrl + C ile durdur. ZIP dosyasını
İndirilenler klasöründe bırak. Git Bash içinde çalıştır.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim8.zip" &&
uv run python manage.py runserver
```

Kurucu, değiştireceği eski dosyaları `.adim8-yedek` altında yedekler. Yerel
değişiklikler varsa kurulumdan önce durur. Testler başarısız olursa bu
kurulumun dosya değişikliklerini geri alır. Testler geçici veritabanı kullanır.
Kurulum kullanıcı, yorum veya oy eklemez. Mevcut tablolar yeterlidir.

Sonraki açılışlarda proje klasöründe `uv run python manage.py runserver` yeterlidir.

## İki hesapla kısa sunum

1. Normal tarayıcı penceresinde birinci hesapla oturum aç. [Ana sayfada](http://127.0.0.1:8000/)
   Menemen tarifine tıkla. Kalbe bas. **Profilim → Favorilerim** bölümünde
   tarifin göründüğünü göster. Tekrar tarife dön.
2. **Püf noktaları** alanına “Domatesleri eklemeden önce biberleri biraz çevir.”
   yazıp paylaş. **Yorumlar** alanına da bir deneme yorumu yaz.
3. Ctrl + Shift + N ile gizli pencere aç. Aynı tarifin adresini yapıştır.
   Misafir olarak paylaşımları oku. **Faydalı** düğmesi giriş ekranını açar.
4. İkinci bir hesapla giriş yap veya üye ol. Aynı tüyoya dönünce **Faydalı**
   düğmesine yeniden bas. Tüyo bir oy alır. Yeni bir tüyo eklediğinde de oy alan
   tüyo üstte kalır. Oyu geri almak için **Faydalı buldun** düğmesine bas.
5. İlk pencerede sayfayı yenileyerek diğer hesabın son işlemini göster. Yalnızca
   kendi paylaşımlarında **Sil** bağlantısının göründüğünü kontrol et.
6. İstersen denemeden kalan yorum ve tüyoları tek tek sil, favori kaydını
   profilinden kaldır. Tüyoyu silmek o tüyoya verilen oyları da kaldırır.

## Davranışlar

| İşlem | Kural |
| --- | --- |
| Okuma | Tarifler, kullanıcı adları, yorumlar, tüyolar ve faydalı oy sayıları herkese açıktır. |
| Paylaşma | Giriş gerekir. Boş metin kabul edilmez. Tüyo 500, yorum 1000 karakterle sınırlıdır. |
| Sıralama | Tüyolar oy sayısına göre azalan sırada gösterilir. Eşitlikte en yeni paylaşım öne geçer. İlk tüyoda en az bir oy varsa rozet görünür. Yorumlar en yeniden başlar. |
| Faydalı oyu | Üyeler başkalarının tüyolarına birer oy verebilir, kendi oylarını geri alabilir. |
| Favori | Üyenin kişisel listesi yalnızca kendisine görünür. Listeden çıkarma tarif kaydını etkilemez. |
| Silme | Paylaşım sahibi açık onayla kendi yorum veya tüyosunu silebilir. |

JavaScript açıksa işlem yapılan bölüm güncellenir. Aynı sayfadaki işaretli
malzemeler ve diğer alandaki taslak korunur. Başka pencereden gelen değişiklikler
yenilemeyle görünür. JavaScript kapalıysa normal form gönderimi ve tarife geri
yönlendirme kullanılır.

## Mimariyi anlatırken

Django MVT yapısında Model veriyi, View HTTP isteğini, Template görünümü yönetir.
Sosyal işlemler `social` uygulamasındadır. Tarif ve profil ekranları bu uygulamanın
okuma işlevlerini kullanır.

| Dosya | Sorumluluk |
| --- | --- |
| `social/models.py` | Adım 2'de oluşan Comment, Tip, TipVote ve Favorite tabloları ile benzersizlik kuralları. |
| `social/forms.py` | Yorum ve tüyo metinlerini ilgili model kurallarıyla doğrular. |
| `social/selectors.py` | Listeleme, oy sayısını hesaplama ve üyeye özgü kayıtları bulma sorgularını toplar. |
| `social/services.py` | Paylaşım, favori, oy ve silme iş kurallarını yürütür. |
| `social/urls.py` ile `social/views.py` | POST adreslerini, oturum denetimini ve HTML veya JSON yanıtını yönetir. |
| `recipes/views.py`, `accounts/views.py` | Tarif detayına sosyal içerikleri ve profile kişisel favorileri bağlar. |
| `templates/social/`, `static/css/sosyal.css`, `static/js/sosyal.js` | Formları ve listeleri gösterir, sonuçları ilgili alanda günceller. |

**Decorator örneği.** `@member_action` her yazma işlemini aynı oturum denetimiyle
sarar. `@require_POST` yalnızca POST kabul eder. Kullanıcı kimliği oturumdan,
tarif kimliği adresten alınır. Django'nun CSRF denetimi de formlarda aktiftir.

**Servis katmanı örneği.** Bir üye faydalı oyu verdiğinde görünüm tüyoyu doğru
tarif içinde arar. Servis, üyeyle tüyoyu yazan kişiyi karşılaştırır. Uygunsa
`get_or_create` ile oy kaydını bulur veya oluşturur. Veritabanındaki benzersizlik
kuralı aynı üyenin aynı tüyoya iki kez oy yazmasını engeller. Sorgu katmanı
`Count` ve `Exists` ile oy toplamlarını ve üyenin oy durumunu birlikte getirir.

## Testleri tekrarlama

```bash
uv run python manage.py test tests.test_social
uv run python manage.py test tests
```
