# Adım 7 • Elimdekilerle ne pişer?

## Yerel kurulum

Adım 6 kurulu projede geliştirme sunucusunu Ctrl + C ile durdur.
ZIP dosyasını İndirilenler klasöründe bırak. Git Bash içinde çalıştır.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim7.zip" &&
uv run python manage.py runserver
```

Kurulumun sonunda **ADIM 7 TAMAM** yazısını gördükten sonra
[Ne pişer?](http://127.0.0.1:8000/ne-piser/) sayfasını aç.
Sonraki açılışlarda proje klasöründe yalnızca son komut yeterli.

Ek bağımlılık veya veritabanı şeması değişikliği yoktur. Kurucu değiştireceği
dosyaların eski sürümlerini `.adim7-yedek` altında saklar. Yerel değişikliklerle
karşılaşırsa dosyaları koruyarak durur. Testlerde hata çıkarsa bu çalıştırmada
yazdığı dosyaları geri alır. Örnek tarifleri yeniden yüklemeye gerek yoktur.

## Sınıfta göstermek için

Misafir olarak **Ne pişer?** bağlantısına tıkla. **Tavada kahvaltı** örneği
yumurta, domates, zeytinyağı, tava, tek göz ocak ve 20 dakika seçer. Aynı
seçimi elle yapmak da mümkündür. Örneğin “yogurt” yazıp Enter ile Yoğurt
seçebilirsin. Malzemelerin tamamı için **Tümünü göster** düğmesini kullan.

Örnek katalogdaki ilk üç sonuç aşağıdaki gibidir. Sonradan paylaşılan
tarifler listeye katılır ve sıralamayı değiştirebilir.

| Tarif | Hazır malzemeler | Uyum | Eksik |
| --- | --- | --- | --- |
| Tavada domatesli yumurta | 2/2 | %100 | Yok |
| Menemen | 3/4 | %75 | 2 adet yeşil biber |
| Beyaz peynirli omlet | 2/3 | %67 | 40 g beyaz peynir |

1. **1 eksik** sekmesiyle yalnızca bir malzemesi eksik tariflere bak.
2. **Seçimi düzenle** bağlantısıyla yukarı dön. Yeşil biberi seçip
   **Tarifleri bul** düğmesine bas. Menemen %100 uyuma geçer. Tuz isteğe bağlıdır.
3. Süre sınırını 16 dakikaya indirip tekrar ara. 17 dakikalık Menemen listeden çıkar.
4. **Sıfırla** bağlantısını kullanıp **Ocaksız atıştırmalık** örneğini aç.
   Muzlu yulaf kasesi ocak veya listedeki bir araç olmadan hazırlanabilir.
5. Kendi tarifini test etmek için o tarifin zorunlu malzemelerini, araçlarını
   ve yeterli ocak gözü sayısını seç. Tarifi değiştirdiğinde sonraki arama güncel verileri kullanır.

## Karar kuralları

- Yalnızca kullanılabilir araçları seç. Boş seçim, listelenen araçlardan hiçbirinin
  kullanılamadığı anlamına gelir. Fırının yoksa Fırın seçeneğini boş bırak.
- Ocak başlangıçta bir gözdür. Ocak yok, 1–4 göz veya sınır yok seçilebilir.
  Süre sınırı boşsa süre elemesi yapılmaz. Eşitlik kabul edilir.
- Önce ekipman, ocak gözü ve toplam süre denetlenir. Bu koşullardan birini
  karşılamayan tarif gösterilmez.
- Tarifin en az bir zorunlu malzemesi elinde olmalıdır. İki taneden fazla
  zorunlu malzeme eksikse tarif elenir. İsteğe bağlı malzemeler hesaba katılmaz.
- Uyum yüzdesi, eldeki zorunlu malzeme çeşidinin tüm zorunlu çeşitlere oranının
  100 ile çarpılmasıdır. Kesirler sıralamadan sonra gösterim için yuvarlanır.
  Evdeki miktarlar ölçülmez. Eksik malzemelerin ölçüleri tariften alınır.
- Önce tam uyanlar, ardından bir ve iki eksikler gelir. Her grup kendi içinde
  uyum, süre veya tahmini porsiyon maliyetiyle sıralanır. Maliyeti bilinmeyen
  tarifler maliyet sıralamasında o grubun sonuna gider.
- Herkes öneri alabilir. Seçimler GET parametreleri olarak adreste yer alır.
  Tarayıcı geçmişinde görünebilir, kullanıcının profiline kaydedilmez.

## Mimari ve tasarım deseni

Öneri modülü Django MVT mimarisinde ayrı bir uygulamadır. Kural tabanlı
hesaplama Python içinde çalışır. Harici bir model veya API çağrısı gerekmez.

| Dosya | Görev |
| --- | --- |
| `recipes/urls.py`, `recommendations/urls.py` | İsteği öneri ekranına yönlendirir. |
| `recommendations/forms.py` | Kimlikleri güncel katalogla doğrular, süre ve ocak kısıtlarını denetler. |
| `recommendations/views.py` | GET isteğini alır, servis sonucunu şablona iletir. |
| `recommendations/services.py` | Django ORM ile ilişkileri topluca yükler ve motorun kullanacağı tarifleri hazırlar. |
| `recommendations/engine.py` | Kitchen, Candidate ve Match veri sınıflarıyla uygunluğu ve puanı hesaplar. |
| `templates/recommendations/` | Formu ve sonuç kartlarını gösterir. |
| `static/js/oneriler.js` | Türkçe arama, seçim sayacı ve sonuç sekmelerini yönetir. |
| `static/css/oneriler.css` | Mobil ve masaüstü yerleşimi tanımlar. |
| `tests/test_recommendations.py` | Eşleştirme kurallarını ve Django ekranını ayrı ayrı sınar. |

**Strategy deseni** için `recommend` fonksiyonu bir sıralama fonksiyonu alır.
Kullanıcı “En kısa süre” seçtiğinde servis `by_time` fonksiyonunu,
“En düşük maliyet” seçtiğinde `by_cost` fonksiyonunu, varsayılan seçimde
`by_coverage` fonksiyonunu geçirir. Böylece aynı uygunluk kuralları üç
sıralama seçeneğinde de kullanılır. İlk örnekte Menemen ve beyaz peynirli omlet için birer malzeme eksiktir.
Süreye göre sıraladığımızda 8 dakikalık omlet 17 dakikalık Menemen'in önüne geçer.

**Servis katmanı** sorguları ve veri dönüşümünü üstlenir. Motorun Django
bağımlılığı yoktur. Motora testte veritabanı açmadan küçük bir mutfak ve
tarif listesi verebiliriz.

## Testleri tekrarlama

```bash
uv run python manage.py test tests.test_recommendations
uv run python manage.py test tests
```
