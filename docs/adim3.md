# Ne Pişirsem? • Örnek veriler

Proje ana klasöründe `uv run python manage.py seed_recipes` komutu tarifleri ve menüleri yükler.
Adım 3 kurulumu bu komutu otomatik çalıştırır. Aynı başlangıç verilerini başka bir bilgisayarda
kurmak için önce `uv run python manage.py migrate` komutuyla tabloları oluşturmak yeterlidir.

## Dosyalar

- `recipes/data/tarifler.json` içinde 8 kategoride 56 tarif, 68 malzeme ve 11 ekipman var.
  Her tarifin ölçüleri, porsiyon sayısı, tahmini maliyeti, hazırlık ve pişirme süresi ayrı tutulur.
- `recipes/data/menuler.json` içinde ortak alışverişle hazırlanabilen 6 menü var.
- `recipes/management/commands/seed_recipes.py` verileri modeller aracılığıyla SQLite'a yazar.
- `tests/test_seed.py` içindeki kontrolleri çalıştırmak için `uv run python manage.py test tests.test_seed` kullanılır.

## Varsayımlar

Maliyetler porsiyon başına TL cinsinden örnek tutarlardır. Güncel market fiyatlarıyla doğrulanmadı.
Öğrenci işi etiketi olan 31 tariften 30'u 20 dakika veya daha kısa sürer. Süreler yaklaşık değerlerdir.
Tarifte haşlanmış bakliyat geçiyorsa başlangıçta haşlanmış olduğu varsayılır.
Bıçak, kaşık, kase ve tabak gibi temel gereçler için ayrıca seçim yapılmaz.
Ocaksız tarifler elektrikli bir cihaz gerektirebilir. Örneğin kaşarlı tost için tost makinesi gerekir.
İsteğe bağlı malzemelerin eksikliği sonraki aşamada öneri puanını düşürmemelidir.
Fotoğraflar ve tariflerin gösterildiği web sayfaları bu adımın kapsamı dışındadır.

## Sunumda gösterilebilecek örnek

Yoğurt, salatalık ve haşlanmış nohut ile yoğurtlu nohut salatası yapılabilir.
Aynı üç malzemeye bir lavaş eklenirse nohutlu dürüm de yapılır. Ocaksız nohut menüsü
bu iki tarifi öğle ve akşam için eşler. Salatada nane, dürümde kimyon isteğe bağlıdır.

## Verilerin korunması

Örnek tariflerin yazarı oturum açamayan nepisirsem_editor hesabıdır. Yönetici yetkisi yoktur.
Komut tarifleri yazar ve başlıkla, menüleri başlıkla tanır. Eşleşen kayıtları değiştirmez.
Tarif başlığı değiştirilirse komut eski başlığı tekrar ekleyebilir. Aynı adı kullanan normal
üyelerin tarifleri ayrı kalır. İçe aktarma tek veritabanı işlemi içinde gerçekleşir.
Bir hata olduğunda o çalıştırmadaki eklemeler geri alınır.
