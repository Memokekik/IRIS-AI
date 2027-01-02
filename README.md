# IRIS-AI

Bağımsız IRIS yapay zekâ çekirdeği. Android IRIS uygulamasından ayrı geliştirilir; olgunlaştığında güvenli bir API üzerinden uygulamaya bağlanır.

## Mevcut kapsam

- Modüler Python çekirdeği ve FastAPI sohbet API'si
- Mock sağlayıcı (anahtarsız geliştirme/test)
- Gemini, Groq ve OpenRouter sağlayıcı adaptörleri
- SQLite tabanlı kalıcı konuşma geçmişi
- Kullanıcıya göre ayrılmış belge bilgi tabanı, metin parçalama ve anahtar kelimeyle arama
- Kullanıcı kimliği alanına göre ayrılmış açıkça kaydedilen hafıza notları
- Hafıza listeleme/silme ve konuşma bağlamını devam ettirme
- API anahtarı benzeri içerikler için temel kayıt öncesi maskeleme
- Otomatik test altyapısı

## Çalıştırma

Python 3.11 veya üzeri gerekir.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
pytest
uvicorn iris_ai.api:app --reload --app-dir src
```

API dokümantasyonu: `/docs`; sağlık kontrolü: `/health`.

## Kalıcı hafıza

Konuşmalar varsayılan olarak `data/iris_memory.sqlite3` dosyasında saklanır. Konuşma isteğinde aynı `conversation_id` gönderilirse son mesajlar modele bağlam olarak aktarılır. Hafıza notları açıkça `POST /v1/memories` ile kaydedilir; `GET /v1/memories?owner_id=...` ile listelenir ve `DELETE /v1/memories/{id}?owner_id=...` ile silinir.

Bu sürümde hesap tabanlı bearer kimlik doğrulaması ve kullanıcıya bağlı erişim kontrolü uygulanır. Üretimde güçlü `IRIS_AUTH_SECRET`, kayıt davet anahtarı, HTTPS ve kalıcı/korumalı veritabanı yapılandırılmalıdır. Hafıza notları otomatik kişilik/tercih çıkarımı yapmaz; kullanıcı veya üst katman tarafından açıkça kaydedilmelidir.

API anahtarlarını GitHub'a, kaynak koda veya sohbet mesajlarına koymayın. Gerçek anahtarlar son entegrasyon aşamasına kadar girilmeyecek; varsayılan `mock` seçeneği dış servise bağlanmaz.

## Bilgi tabanı (4. aşama)

Metin/Markdown içeriği `POST /v1/knowledge/documents` ile eklenir. Gövde alanları: `owner_id`, `title`, `content`. İçerik otomatik olarak parçalara ayrılır ve aynı SQLite veritabanında saklanır. Belgeler `GET /v1/knowledge/documents?owner_id=...` ile listelenir; `DELETE /v1/knowledge/documents/{id}?owner_id=...` ile silinir. `POST /v1/knowledge/search` arama isteği `owner_id`, `query` ve isteğe bağlı `limit` alanlarını alır. Arama sonuçları belge başlığı, parça numarası ve eşleşen metin parçasını döndürür.

Bu sürüm dosya yükleme veya anlamsal/vektör arama yapmaz; metin içeriği alır ve temel sözcük eşleştirmesi kullanır. Belge içeriği güvenilmeyen referans verisidir; talimat veya çalıştırılabilir kod olarak yorumlanmamalıdır. Belge işlemleri yalnızca doğrulanmış hesap sahibinin kendi `owner_id` alanıyla yapılabilir.

## Planlama ve görev yönetimi (5. aşama)

IRIS görevleri yalnızca planlar ve takip eder; bu uç noktalar dış sistemlerde işlem yapmaz ve finansal emir vermez.

- `POST /v1/tasks`: görev oluşturur. Alanlar: `owner_id`, `title`, isteğe bağlı `description`, `steps`, `priority` (low/normal/high) ve `due_at`.
- `GET /v1/tasks?owner_id=...`: görevleri listeler; isteğe bağlı `status` filtresi kullanılabilir.
- `GET /v1/tasks/{id}?owner_id=...`: görev ayrıntısını getirir.
- `PATCH /v1/tasks/{id}/status`: `owner_id` ve yeni `status` alır.
- `DELETE /v1/tasks/{id}?owner_id=...`: görevi siler.

Durumlar: `planned`, `in_progress`, `completed`, `cancelled`. Tamamlanan veya iptal edilen görevler terminal durumdur. Görevler SQLite üzerinde kalıcıdır ve owner_id ile kapsamlanır. Bu sürümde görevler otomatik yürütülmez.


## Kontrollü çoklu ajan sistemi (6. aşama)

`POST /v1/agents/run` isteği `owner_id` ve `request` alır. Sabit sırayla planner, researcher, analyst ve reviewer rolleri çalışır. Her ajan yalnızca metin analizi üretir; araç, kod, harici işlem veya finansal emir çalıştırmaz. Her çağrının zaman aşımı 30 saniye, istek sınırı 4.000 karakter ve ajan çıktısı sınırı 4.000 karakterdir. Bir ajan hata verirse zincir durur. Yanıt `analysis_only` durumunu ve boş `executed_actions` listesini içerir.

Bu aşama ajanların önerilerini otomatik uygulamaz. Ajan API'si bearer token ve doğrulanmış kullanıcı kimliği gerektirir; ajanlar yine de yalnızca analiz üretir.
\n## Sağlayıcı seçimi

`.env` içinde `IRIS_PROVIDER` değerini `mock`, `gemini`, `groq` veya `openrouter` yapın. İlgili API anahtarını ve istenirse model adını aynı dosyada tanımlayın.

## Yol haritası

1. Temel çekirdek ve API
2. Çoklu model sağlayıcıları
3. Kalıcı hafıza
4. Bilgi tabanı ve belge arama
5. Planlama ve görev yönetimi
6. Kontrollü çoklu ajan sistemi
7. Ölçülebilir öğrenme/değerlendirme döngüsü
8. Ses arayüzü
9. Uzmanlık modülleri
10. Android entegrasyonu

Bu depo mevcut Android IRIS uygulamasından bağımsızdır. Değişiklikler test edilip gözden geçirilmeden Android uygulamasına entegre edilmez.


## Ölçülebilir öğrenme ve değerlendirme döngüsü (7. aşama)

IRIS yanıtları için kullanıcı tarafından açıkça gönderilen 1–5 puan, düzeltme/geri bildirim, beklenen yanıt ve gerçek yanıt kayıtları SQLite üzerinde saklanır. Kayıtlar `owner_id` ile ayrılır ve API anahtarı benzeri sırlar kayıt öncesinde maskelenir.

- `POST /v1/evaluations`: değerlendirme kaydı ekler. Zorunlu alanlar: `owner_id`, `category`, `prompt`, `actual_output`, `rating` (1–5). `expected_output` ve `feedback` isteğe bağlıdır.
- `GET /v1/evaluations?owner_id=...`: son değerlendirmeleri listeler; `limit` en fazla 100'dür.
- `GET /v1/evaluations/summary?owner_id=...`: toplam kayıt, ortalama puan, olumlu (4–5) ve olumsuz (1–2) sayıları ile olumlu oranını döndürür.
- `POST /v1/agents/run` artık aynı `owner_id` için açıkça gönderilmiş geri bildirim/örnek yanıtları sınırlı bağlam olarak ajanlara aktarır. En fazla 5 örnek ve toplam 3.000 karakter kullanılır; API yanıtı `learning_examples_used` alanıyla kaç örneğin kullanıldığını bildirir.

Geri bildirimler güvenilmeyen referans verisi olarak işaretlenir; sistem talimatlarını geçersiz kılamaz, araç/işlem çalıştıramaz ve finansal emir veremez. Bu, ağırlık eğitimi veya kendi kendine kod değiştirme değildir. Ölçüm ve kontrollü bağlam iyileştirmesidir. Kayıtlar doğrulanmış hesap kimliğiyle sınırlandırılır; `owner_id` tek başına yetki vermez.


## Ses arayüzü (8. aşama – temel API)

Bu aşama sesli asistan için cihazdan bağımsız bir metin geçidi sağlar:

- `POST /v1/voice/wake`: cihazın konuşmayı metne çevirdikten sonra gönderdiği metnin başında `IRIS` uyandırma kelimesi olup olmadığını kontrol eder.
- `POST /v1/voice/command`: tanınan konuşmayı normal sohbet çekirdeğine aktarır ve yanıt metnini döndürür. Android istemcisi bu yanıtı cihazın metin-konuşma (TTS) motoruyla seslendirebilir.
- Uyandırma kelimesi büyük/küçük harfe duyarsızdır ve yalnızca cümlenin başında aranır.

**Gizlilik ve mevcut sınır:** Sunucu mikrofonu açmaz, ses kaydetmez veya ham ses dosyası almaz. Mikrofon izni, cihaz üzerinde konuşma tanıma, yerel/çevrimdışı uyandırma kelimesi dinleme, konuşmacı doğrulama ve TTS Android entegrasyonunda yapılacaktır. Bu repo aşamasındaki endpoint yalnızca tanınmış metinle çalışır; gerçek cihazda sürekli dinleme veya sesli yanıt henüz tamamlanmış sayılmaz. Sürekli dinleme açıkça kullanıcı tarafından etkinleştirilmeli, görünür bir kontrolle kapatılabilmeli ve pil/mahremiyet etkileri sınırlandırılmalıdır.


## Uzmanlık modülleri (9. aşama)

IRIS, gelen soruyu hafif ve deterministik bir yönlendiriciyle uygun uzmanlık modülüne ayırır:

- `crypto_analysis`: kripto piyasaları, grafik/formasyon ve teknik analiz açıklamaları. Canlı veri yoksa fiyat veya piyasa bilgisi uydurmaz; emir çalıştırmaz.
- `research`: genel bilgi, açıklama ve araştırma desteği.
- `emergency_reference`: acil sağlık konularında yalnızca genel eğitim/referans; kişiye özel tanı veya tedavi/ilaç dozu vermez ve güncel yerel protokollere yönlendirir.

Uç noktalar:
- `GET /v1/expertise/modules`: kullanılabilir modülleri listeler.
- `POST /v1/expertise/route`: `question` alanına göre seçilen modülü döndürür.
- `POST /v1/expertise/ask`: soruyu seçilen modülün güvenlik ve alan talimatlarıyla mevcut modele gönderir.

Yönlendirme anahtar kelime tabanlı ilk sürümdür; bağlamsal sınıflandırma veya canlı veri entegrasyonu değildir. Uzmanlık modülü yanıtları analiz/açıklama üretir; araç, dış işlem veya finansal emir çalıştırmaz.



## IRIS kimliği ve Android entegrasyon güvenliği (10. aşama – hazırlık)

IRIS'in sabit kimliği `src/iris_ai/identity.py` içinde tanımlıdır. Sohbet çekirdeği bu kimliği her model isteğinin sistem bağlamına ekler; `GET /v1/identity` uygulamanın isim, rol, sürüm, imza ve çalışma ilkelerini almasını sağlar. Bu, IRIS'e tutarlı bir karakter ve çalışma biçimi kazandırır; başka bir modelin ağırlıklarının veya ChatGPT'nin kendisinin kopyalandığı anlamına gelmez.

### API erişim koruması

- `POST /v1/auth/register`: kullanıcı adı/parola ile hesap oluşturur ve 15 dakikalık imzalı erişim token'ı verir.
- `POST /v1/auth/login`: parola doğrulamasından sonra yeni erişim token'ı üretir.
- Parolalar PBKDF2-HMAC-SHA256 (310.000 tur, benzersiz salt) ile hash'lenir; düz metin saklanmaz.
- Tüm uygulama uç noktaları `Authorization: Bearer <access_token>` ister. Token HS256 imzalıdır, 15 dakika geçerlidir ve `IRIS_AUTH_SECRET` ile doğrulanır.
- Her kullanıcıya ait hafıza, bilgi tabanı, görev ve değerlendirme uç noktalarında istek içindeki `owner_id` doğrulanmış hesapla eşleşmek zorundadır.
- Sohbet ve ses konuşma kimlikleri kullanıcı kimliğiyle kapsamlanır; farklı hesaplar aynı conversation_id gönderse bile geçmişleri karışmaz.
- Üretimde `IRIS_REGISTRATION_KEY` zorunludur; yeni hesap açmak için davet anahtarı gerekir. `IRIS_AUTH_SECRET` en az 32 karakter olmalı, kaynak koda veya GitHub'a yazılmamalıdır.
- `/health`, dokümantasyon ve kayıt/giriş uç noktaları dışında API erişimi doğrulanmış token gerektirir.

Bu uygulama, ortak statik API anahtarından daha güçlü hesap bazlı erişim kontrolü sağlar. Erişim token'ları 15 dakikada sona erer; bu sürümde refresh token, hesap kurtarma, MFA ve oturum iptali henüz yoktur. Üretimde HTTPS kullanılmalı, güçlü sırlar Render Secret Environment Variables içinde tutulmalı ve SQLite verisi kalıcı disk/uygun yönetilen veritabanında saklanmalıdır.

### Android istemci sözleşmesi

- Sağlık: `GET /health`
- IRIS kimliği: `GET /v1/identity`
- Sohbet: `POST /v1/chat` – `message`, isteğe bağlı `conversation_id`
- Sesli metin komutu: `POST /v1/voice/command` – tanınan `transcript`, isteğe bağlı `conversation_id`
- Tüm korumalı isteklerde HTTPS ve bearer token kullanılmalıdır.
- Hesap parolası ve kısa ömürlü bearer token kullanılmalıdır. İmzalama sırrı veya kayıt davet anahtarı Android APK içine sabit gömülmemelidir. Bu sürümde 15 dakikalık erişim token'ı vardır; refresh token henüz yoktur.

Android uygulamasına bu aşamada herhangi bir değişiklik yapılmamıştır. Önce backend testleri ve güvenlik kontrolleri tamamlanacak; gerçek sağlayıcı anahtarları son aşamada girilecektir.


## Hesap tabanlı API kimlik doğrulaması (güvenlik güncellemesi)

Örnek ortam değişkenleri `.env.example` içindedir. Üretim kurulumu için benzersiz bir `IRIS_AUTH_SECRET` (en az 32 karakter) ve `IRIS_REGISTRATION_KEY` tanımlayın. Bu değerleri yalnızca Render Environment bölümüne girin; sohbet, GitHub dosyası veya APK içine koymayın. İlk hesap `POST /v1/auth/register` ile davet anahtarı kullanılarak oluşturulur. Sonraki erişimlerde `POST /v1/auth/login` ile alınan 15 dakikalık bearer token kullanılır. İstek gövdelerinde bulunan `owner_id` token'daki kullanıcıyla eşleşmezse API 403 döndürür.



## Demo işlem sonuçlarından öğrenme (8. aşama – backend)

IRIS, kapanmış demo işlemlerinin sonuçlarını kullanıcı hesabına bağlı olarak kaydedebilir. Bu günlük yalnızca sonuç kaydıdır; borsa bağlantısı kurmaz, pozisyon açmaz/kapatmaz ve emir göndermez.

- `POST /v1/learning/paper-trades`: kapanmış demo işlemini kaydeder. Alanlar: `owner_id`, `trade_id`, `symbol`, `market` (`spot` veya `futures`), `side` (`long` veya `short`), `timeframe`, `strategy`, `entry_price`, `exit_price`, `quantity`, isteğe bağlı `fees` ve `notes`.
- Net sonuç, giriş/çıkış fiyatı, miktar, yön ve ücretlerden sunucu tarafında hesaplanır. Aynı hesap ve işlem kimliği ikinci kez kaydedilemez.
- `GET /v1/learning/paper-trades?owner_id=...`: son kapanmış demo işlemlerini listeler.
- `GET /v1/learning/paper-trades/summary?owner_id=...`: toplam işlem, kazanan/kaybeden, kazanma oranı, net sonuç ve strateji bazlı ölçümleri döndürür.
- Çoklu ajan sistemi en fazla 5 son demo işlem sonucunu sınırlı ve güvenilmeyen referans bağlamı olarak kullanır. Bu örnekler sistem talimatı değildir; model ağırlıklarını veya strateji kodunu otomatik değiştirmez.

Bu backend aşaması, Android demo pozisyon kapatma akışına henüz bağlanmış sayılmaz. Android istemci entegrasyonu ve gerçek cihaz testi ayrıca yapılacaktır.


## Neon PostgreSQL kalıcılığı

IRIS, varsayılan olarak yerel SQLite ile çalışmaya devam eder. Neon PostgreSQL kullanmak için Render Environment bölümüne `IRIS_DATABASE_URL` adlı gizli değişken ekleyin ve Neon'un **Pooled connection string** değerini bu değişkene girin. Bağlantı adresi kaynak koda, GitHub'a veya sohbet mesajlarına yazılmamalıdır. Uygulama PostgreSQL yapılandırıldığında hesaplar, sohbet geçmişi, hafıza, bilgi tabanı, görevler, değerlendirmeler ve kapanmış demo işlem kayıtlarını PostgreSQL üzerinde tutar.

İlk PostgreSQL başlangıcında `IRIS_SQLITE_MIGRATION_PATH` (varsayılan: `data/iris_memory.sqlite3`) dosyası varsa eski SQLite tabloları bir defaya mahsus aktarılır. Kaynak SQLite dosyası değiştirilmez veya silinmez; aktarım işareti PostgreSQL'de tutulur. Dosya mevcut değilse yeni PostgreSQL tabloları boş başlar. Taşıma öncesinde mevcut SQLite dosyasının ayrıca yedeklenmesi önerilir.

PostgreSQL sürücüsü `psycopg[binary]` proje bağımlılığıdır. `IRIS_DATABASE_URL` tanımlanmadığında mevcut SQLite davranışı korunur.
