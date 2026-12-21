# Adım 10 · Genişletilmiş tarif kütüphanesi

Bu paket, Adım 9’un üzerine 2.625 tarif ekler. 56 örnek tarifin tamamının bulunduğu temiz kurulumda 2.681 tarif, 10 kategori, 312 malzeme ve 15 araç gereç olur. Öğrenci İşi etiketli 760 tarif ve ocak gerektirmeyen 798 tarif bulunur. Ocaksız tariflerde fırın veya mikrodalga gerekebilir.

## Kurulum

Sunucuyu Ctrl+C ile durdur. Windows’ta ZIP dosyasını İndirilenler klasöründe bırak ve Git Bash üzerinden çalıştır. Ek paket gerekmez.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim10.zip" &&
uv run python manage.py runserver
```

Kurucu önce mevcut proje sürümünü denetler. Değiştirilecek eski dosyalar ve SQLite veritabanı proje içindeki `.adim10-yedek` dizinine zaman damgasıyla kaydedilir. Yedek, hesap verilerini de içerebileceği için teslim paketine dahil edilmemelidir. Kurucu, yerel değişikliklerle çakışırsa dosya adını gösterip durur. Uygulama testleri ayrı bir test veritabanı kullanır. Testler başarılı olunca asıl veritabanına aktarım yapılır.

Aynı başlıklı bir üye tarifi varsa üyenin kaydı kalır. Arşivdeki eş adlı kayıt atlanır. Büyük küçük harf ve Türkçe karakter farkları karşılaştırmada eşdeğer sayılır. Yeniden kurulum önceki tarifleri silmez. Yükleme sırasında yazılan toplam sayılar kullanılan veritabanını yansıtır.

## Sunumda gösterilebilecek örnekler

1. [Keşfet](http://127.0.0.1:8000/) ekranında arama alanına **izmir kofte** yaz. İzmir köfteyi açıp kişi sayısını 4’ten 8’e çıkar. 400 g kıyma 800 g, tahmini toplam da 368 ₺ yerine 736 ₺ görünür.
2. [Öğrenci İşi](http://127.0.0.1:8000/ogrenci-isi/?butce=20&sure=10#tarifler) sayfasında 20 ₺ ve 10 dakika sınırlarını dene. Başlangıç verilerinde 79 tarif listelenir.
3. [Ne pişer?](http://127.0.0.1:8000/ne-piser/) sayfasında yoğurt, su ve tuz seç. Araç seçmeden 0 göz ocak ve en fazla 5 dakika ile ara. Ayran tam eşleşir.
4. **Hamur İşi** kategorisinde lahmacunu, **İçecek** kategorisinde limonatayı ara. **Daha fazla tarif göster** ile sonuçları genişlet.
5. Herhangi bir yeni tarifin ayrıntısında **Temsili fotoğraf ve kaynak bilgisi** bağlantısını aç.

## Veri kaynağı ve işleme

- [Turkish Recipes 175K](https://huggingface.co/datasets/mmkocak/turkish-recipes-175K/tree/3f77bffa83f6542f196e81795b7214c2fc77394a) derlemesi, Muhammed Locak, 2026. Kaynakta belirtilen Apache 2.0 lisans metni `docs/katalog-APACHE-2.0.txt` dosyasında yer alır. Derleme ilk yayımlayan sitelerin ve yazarların adlarını vermez.
- Üç bölüme yayılmış 174.975 kayıttan hazırlama süresi, porsiyon, ölçü, başlık ve yapılış kontrolleriyle bir seçki oluşturuldu. 2.591 kayıt bu derlemeden uyarlandı. 34 tarif proje için ayrıca yazıldı. Malzeme adları ve ölçüleri standartlaştırıldı. Tekrarlanan adlar ve ölçüleri de aynı olan listeler elendi. Aynı yemeğin farklı yöntemle hazırlanabilen çeşitleri bulunabilir.
- `recipes/data/arsiv.json` dosyasında `source` alanı kaynak bölümü ve birden başlayan satır numarasını içerir. Proje için yazılan tariflerde bu alan boştur. Kategori, ekipman, zorluk, süre ve maliyet alanları otomatik eşleştirmeler veya yaklaşık değerler içerebilir. Kaynak veriler ve bütün tarifler mutfakta tek tek doğrulanmadı.
- Porsiyon maliyeti, yaygın malzeme grupları için belirlenen örnek birim maliyetlerden veya elle girilen tahminlerden gelir. Fiyatlar güncel piyasa verisi değildir. Yeni seçkide öğrenci etiketi için en fazla 35 ₺, 30 dakika, 8 zorunlu malzeme ve kolay ya da orta zorluk aranır. Mikser, merdane veya oklava gerektirenler bu etiketi almaz. İlk 56 tarifin kendi etiketleri korunur.
- 354 temsili yemek fotoğrafı Flickr ve Wikimedia Commons üzerinden alınmıştır. Yakın yemekler ortak fotoğraf kullanabilir. Görsel eşleştirmeleri `recipes/data/arsiv_gorselleri.json` dosyasındadır. Her fotoğrafın atfı ve lisans bağlantısı [kaynak sayfasında](http://127.0.0.1:8000/static/arsiv-kaynaklari.html) yer alır. Tarif ve fotoğraflar yereldir. Siteyi açmak için dış tarif servisi gerekmez.

## Mimari ve bakım

- `recipes/management/commands/seed_archive.py` Django yönetim komutudur. İçe aktarımı sayfa isteklerinden ayırır. Alan denetiminden sonra kayıtları toplu olarak yazar. Veritabanında bir yazma hatası olursa işlemin tamamı geri alınır. Tabloların yapısı değişmez.
- `recipes/views.py` ilk kartlarla birlikte kalan kayıtların hafif bir arama dizinini gönderir. `static/js/mutfak.js` filtreleri katalog genelinde uygular ve kartları 12’şerli gruplar halinde oluşturur. Tarayıcıda arama ve daha fazla kart gösterme için JavaScript açık olmalıdır.
- `recommendations/services.py` seçili zorunlu malzemelerden en az birini içeren adayları önce veritabanında süzer. Ardından mevcut öneri motoru uygunluk ve puanlamayı gerçekleştirir.
- Görsel eşleştirme ve kategori sırası `recipes/presentation.py` içindedir. Maliyet ve porsiyon hesabı önceki sürümün hesap servislerini kullanır.

Yeni bir veritabanı oluşturulduğunda proje dizininde aşağıdaki komutlar sırayla çalıştırılabilir. Mevcut kurulum için ZIP bunlardan arşiv aktarımını zaten yapar.

```bash
uv run python manage.py migrate &&
uv run python manage.py seed_recipes &&
uv run python manage.py seed_archive
```

Arşiv testlerini tekrarlamak için `uv run python manage.py test tests.test_archive` komutunu çalıştır. Tüm proje için `uv run python manage.py test tests` komutunu kullan.
