# Ne Pişirsem? • Mimari ve veritabanı

Tek bir Django projesi içinde beş uygulama var. Hepsi aynı SQLite veritabanını kullanıyor.
Bu yapıya modüler monolit denir. Bir modül diğerindeki tabloya anahtar ile bağlanabilir.
Projeyi çalıştırmak için bir Django süreci yeterli olur.

## Kodun yerleşimi

| Uygulama | Bu adımda | İleride |
| --- | --- | --- |
| accounts | Django'nun yerleşik kullanıcısını kullanır | Kayıt, giriş ve profil sayfaları |
| recipes | Kategori, malzeme, araç gereç, tarif, tarif malzemesi, hazırlık adımı | Arama ve tarif paylaşma |
| recommendations | Modül klasörü | Kısıt kontrolü ve tarif puanlama |
| student | Ekonomik menü ve menü öğünü | Süre ve porsiyon maliyetine göre listeleme |
| social | Favori, yorum, tüyo ve oy | Kullanıcı etkileşimi ve bildirimler |

Django'nun MVT yapısında model veriyi ve veri kurallarını tanımlar. View isteği karşılar.
Template kullanıcıya gösterilen HTML'i üretir. Bu aşama veri modelini ve yönetim paneli
kayıtlarını kapsar. Sayfalar ve öneri kuralları sonraki adımlarda eklenecek.

## İlişkileri anlatmak için bir örnek

Bir tarifin bir yazarı ve bir kategorisi vardır. Her yazar birden fazla tarif yazabilir.
Yumurta hem menemen hem omlet tarifine girebilir. Ölçü değişebildiği için "2 adet" bilgisi
malzemenin kendi kaydında değil, tarif ile malzemeyi bağlayan RecipeIngredient satırında tutulur.
Aynı satır malzemenin isteğe bağlı olup olmadığını da saklar.

- RecipeStep, adımları tarif içinde 1'den başlayan benzersiz sıra numaralarıyla tutar.
- Equipment fırın, tava ve tencere gibi gereçleri saklar. Recipe.burners_required aynı anda
  gerekli ocak gözü sayısıdır. 0 ocaksız, 1 tek gözle yapılabilen tarifleri ifade eder.
- Recipe.total_minutes hazırlık ve pişirme dakikalarının toplamıdır. Bu değeri iki kez saklamıyoruz.
- Recipe.cost_per_serving kişi başı tahmini TL tutarıdır. Boş değer maliyetin bilinmediğini belirtir.
- MealPlanItem bir tarifin hangi menünün hangi öğününde kullanıldığını saklar.
- Favorite aynı kullanıcı ve tarif için, TipVote ise aynı kullanıcı ve tüyo için benzersizdir.

## Kontrol

Proje ana klasöründen `uv run python manage.py test tests` komutu geçici veritabanında testleri çalıştırır.
`uv run python manage.py showmigrations recipes social student` çıktısında her uygulamanın
ilk geçişi [X] işaretli olmalıdır. Uygulama veritabanına bu adımda örnek tarif girilmez.
