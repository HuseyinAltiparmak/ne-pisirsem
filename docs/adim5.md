# Ne Pişirsem? • Üyelik ve profil

## Çalıştırma

Adım 4 çalışan projede geliştirme sunucusunu Ctrl + C ile durdur. ZIP dosyasını
İndirilenler klasöründe bırak. Git Bash'te bu komutları çalıştır.

```bash
cd ~/ne-pisirsem &&
uv run python "$HOME/Downloads/ne_pisirsem_adim5.zip" &&
uv run python manage.py runserver
```

Sonraki açılışlarda proje klasöründeki son komut yeterlidir.
Kayıt için kullanıcı adı ve şifre gerekir. E-posta, ad ve soyad isteğe bağlıdır.
Kullanıcı adı girişte büyük ve küçük harfe duyarlıdır. E-posta doğrulama ve
şifre sıfırlama bu adımda yoktur.

## Sayfalar

| Adres | Kim kullanabilir? | Görev |
| --- | --- | --- |
| / | Herkes | Tarifleri inceleme |
| /kayit/ | Misafir | Hesap oluşturup otomatik giriş yapma |
| /giris/ | Misafir | Kullanıcı adı ve şifreyle giriş yapma |
| /profil/ | Üye | Kendi paylaşım geçmişini görme |
| /profil/duzenle/ | Üye | Ad, soyad ve e-posta bilgilerini değiştirme |
| /cikis/ | POST formu | Oturumu sonlandırma |

Yeni üyede Tariflerim sayacı sıfırdır. Örnek tariflerin yazarı ayrı bir katalog hesabıdır.
Tarif paylaşma ve düzenleme bir sonraki adımda eklenecek.

## Sunum için mimari örneği

Django'nun yerleşik User modeli üyeyi tutar. Recipe.author yabancı anahtarı bir tarifi
tek bir üyeye bağlar. Bir üyenin birden fazla tarifi olabilir. Profildeki sorgu
`request.user.recipes` ile başlar. Oturum açan kişi dışındaki yazarların tarifleri bu
listeye girmez.

`accounts/urls.py` gelen adresleri ilgili fonksiyona veya sınıfa yönlendirir.
`accounts/views.py` isteği ve oturumu ele alır. `accounts/forms.py` kullanıcıdan
gelen alanları doğrular. `templates/accounts/` altındaki şablonlar görünümü hazırlar.
Bu görev dağılımı MVT yapısını ve tek sorumluluk ilkesini açıklamak için kullanılabilir.

Decorator örneği olarak `@login_required` profil fonksiyonunun etrafına erişim
kontrolü ekler. Misafir doğrudan /profil/duzenle/ adresini açtığında giriş
sayfasına yönlendirilir. Oturum açtığında düzenleme formuna geri döner.
Bu kontrol tarifleri gösteren herkese açık sayfalara uygulanmaz.

Profil düzenleme formu yalnız oturumdaki kullanıcıyla çalışır. Formun alanları
ad, soyad ve e-posta ile sınırlıdır. Şifre denetimi ve oturum yönetimi Django
tarafından yapılır. Formlarda CSRF belirteci vardır. Çıkış işlemi POST ile yapılır.

## Kontrol

1. Misafir olarak /profil/duzenle/ adresini aç. Giriş ekranı gelmeli.
2. Üye ol bağlantısını izle. Yeni kullanıcı adı ve güçlü bir deneme şifresi ile kaydol.
3. Profilini düzenle ve kaydet. Profilde adın ile 0 tarif görünmeli.
4. Çıkış yap. Tarifleri gezebildiğini ve profil için tekrar giriş istendiğini kontrol et.
5. Aynı hesapla giriş yap. Kaydettiğin isim görünmeli.

Otomatik hesap testleri `uv run python manage.py test tests.test_accounts` komutuyla
geçici veritabanında çalışır. Tüm proje testleri için `uv run python manage.py test tests`
komutunu kullan.
