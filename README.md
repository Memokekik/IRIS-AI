# IRIS-AI

Bağımsız IRIS yapay zekâ çekirdeği. Android IRIS uygulamasından ayrı geliştirilir; olgunlaştığında güvenli bir API üzerinden uygulamaya bağlanır.

## Mevcut kapsam

- Modüler Python çekirdeği ve FastAPI sohbet API'si
- Mock sağlayıcı (anahtarsız geliştirme/test)
- Gemini, Groq ve OpenRouter sağlayıcı adaptörleri
- Ortam değişkenleriyle sağlayıcı/model seçimi
- Sağlayıcı hatalarını güvenli biçimde API yanıtına dönüştürme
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

## Sağlayıcı seçimi

`.env` içinde `IRIS_PROVIDER` değerini `mock`, `gemini`, `groq` veya `openrouter` yapın. İlgili API anahtarını ve istenirse model adını aynı dosyada tanımlayın. Varsayılan `mock` seçeneği dış servise bağlanmaz.

Gerçek API anahtarlarını GitHub'a, kaynak koda veya sohbet mesajlarına koymayın. `.env` dosyası Git tarafından yok sayılır.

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
