# IRIS-AI

Bağımsız IRIS yapay zekâ çekirdeği. Android IRIS uygulamasından ayrı geliştirilir; olgunlaştığında güvenli bir API üzerinden uygulamaya bağlanır.

## İlk sürümün kapsamı

- Modüler Python çekirdeği
- Sağlayıcıdan bağımsız model arayüzü
- API anahtarı gerektirmeyen mock sağlayıcı
- FastAPI sağlık ve sohbet uç noktaları
- Otomatik test altyapısı

## Geliştirme ortamı

Python 3.11 veya üzeri gerekir.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
uvicorn iris_ai.api:app --reload --app-dir src
```

API dokümantasyonu: `/docs`

## Güvenlik

- Gerçek API anahtarlarını GitHub'a, kaynak koda veya sohbet mesajlarına koymayın.
- Yerel geliştirme için `.env.example` dosyasını kopyalayıp `.env` oluşturun.
- İlk aşamada varsayılan sağlayıcı mock'tur; dış servise istek göndermez.
- Bu depo, mevcut Android IRIS uygulamasından bağımsızdır.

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
