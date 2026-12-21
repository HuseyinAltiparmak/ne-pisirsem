# Ne Pişirsem? • Tarif paylaşma ve yönetimi

## Kurulum

Adım 5 kurulu olmalı. Geliştirme sunucusunu Ctrl + C ile durdur. ZIP dosyasını
İndirilenler klasöründe bırak. Git Bash içinde şu komutları çalıştır.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim6.zip" &&
uv run python manage.py runserver
```

Mevcut Django ve Pillow yeterli. Kurulum önceki sürümle eşleşmeyen dosyaları
korur ve çakışma varsa durur. Değiştireceği dosyaları `.adim6-yedek` altına
kopyalar. Testler geçmezse kurulumun yaptığı dosya değişikliklerini geri alır.
Uygulama veritabanının şeması değişmez. Testler ayrı veritabanında çalışır.
Sonraki açılışlarda proje klasöründe yalnızca son komutu çalıştır.

## Kullanım ve kısa sunum denemesi

1. Çıkış yapıp üst menüde **Tarif paylaş** bağlantısına tıkla. Giriş yaptıktan
   sonra tarif formu açılır. Telefonda aynı bağlantı açılır menüdedir.
2. **Muzlu yoğurt** başlığını yaz. Kahvaltılık, Kolay, 3 dk hazırlık, 0 dk pişirme,
   1 porsiyon ve 0 göz ocak seç. Öğrenci İşi kutusunu işaretle.
3. Yoğurt için 1 kâse, Muz için 1 adet gir. **Malzeme ekle** düğmesiyle satır ekle.
   Malzemelerin en az biri zorunlu olmalı. Ölçüleri malzeme adından ayrı yaz.
4. İlk adıma “Muzu dilimle.”, ikinciye “Yoğurtla karıştır.” yaz.
   Oklar sıralamayı değiştirir. Her iki listede de üst sınır 60 satırdır.
5. Dilersen yemeğin fotoğrafını seç. JPG, PNG veya WebP en çok 10 MB ve 36 megapiksel
   olabilir. Yüklemeler `media/recipes/` altında tutulur. Fotoğrafsız tarifte
   varsayılan kapak kullanılır. Form bir hata verirse seçtiğin yeni fotoğrafı tekrar seç.
6. **Tarifi paylaş** düğmesiyle kaydet. Tarif detaydan, Keşfet, Öğrenci İşi ve
   Profilim sayfalarından açılabilir. Üyenin kullanıcı adı herkese açık görünür.
7. Profilim altında **Düzenle** ile ölçüyü değiştir ve kaydet. Ayrı bir tarayıcı
   oturumundan aynı tarifi açınca düzenleme ve silme bağlantıları görünmez.
8. Deneme tarifini kaldırmak istersen kendi hesabından **Sil** seçeneğini aç.
   **Vazgeç** hiçbir kayıt değiştirmez. **Evet, sil** işlemi kalıcıdır.

## Mimariyi anlatırken

Django'nun Model–View–Template (MVT) yapısı içinde HTTP işlemleri, iş kuralları ve
arayüz ayrı dosyalardadır. Üyenin ölçü değişikliği bu ayrımı göstermek için iyi bir örnektir.

| Dosya | Sorumluluk |
| --- | --- |
| `recipes/urls.py` | Yeni tarif, düzenleme ve silme adreslerini ilgili görünüme bağlar. |
| `recipes/editor.py` | Oturumu denetler, yalnızca o üyeye ait tarifi bulur ve formu işler. |
| `recipes/forms.py` | Ana formu, tekrarlanabilen malzemeleri ve adımları doğrular. Fotoğrafı denetleyip JPEG olarak hazırlar. |
| `recipes/ingredients.py` | Malzemeleri yazım farklarına rağmen ortak bir adla eşleştirir. |
| `recipes/services.py` | Tek işlem içinde tarifi, ekipman ilişkilerini, ölçüleri ve adım sırasını kaydeder. |
| `recipes/models.py` | Recipe, RecipeIngredient ve RecipeStep tablolarını ve kısıtları tanımlar. |
| `templates/recipes/editor.html` ve `static/js/tarif.js` | Formu gösterir, satır ekler, sıralamayı ve fotoğraf önizlemesini günceller. |
| `templates/accounts/profile.html` | Üyenin paylaşımlarını ve yönetim bağlantılarını gösterir. |

Tarif sahibi oturumdan belirlenir. Kullanıcının adres çubuğundaki tarif numarasını
değiştirmesi yetki kazandırmaz. GET yalnızca ekranı açar. Değişiklikler CSRF
korumalı POST istekleriyle yapılır.

Ölçü her tarifte farklı olabilir. Bu yüzden Yoğurt kaydı herkes için ortaktır,
“1 kâse” bilgisi yalnızca bu tarife ait RecipeIngredient satırındadır.
Düzenlemede tarifin kimliği korunur. Servisteki `transaction.atomic()` sayesinde bir
adımın yazılması başarısız olursa veritabanındaki diğer değişiklikler de geri alınır.
Dosya depolama veritabanından ayrıdır. Değiştirilen fotoğraf, işlem başarıyla
tamamlandıktan sonra başka bir tarifte kullanılmıyorsa kaldırılır.

## Testleri tekrarlama

```bash
uv run python manage.py test tests.test_recipes_editor
uv run python manage.py test tests
```
