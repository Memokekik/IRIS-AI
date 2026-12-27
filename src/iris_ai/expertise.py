"""Deterministic expertise routing and bounded domain instructions."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ExpertiseModule:
    module_id: str
    name: str
    description: str
    keywords: tuple[str, ...]
    instructions: str


MODULES: tuple[ExpertiseModule, ...] = (
    ExpertiseModule(
        module_id="crypto_analysis",
        name="Kripto ve teknik analiz",
        description="Kripto piyasaları, fiyat hareketleri, grafik formasyonları ve risk açıklamaları.",
        keywords=(
            "kripto", "coin", "bitcoin", "btc", "ethereum", "eth", "binance",
            "grafik", "mum", "formasyon", "destek", "direnç", "hacim",
            "rsi", "macd", "breakout", "kırılım", "kirilim", "trend", "altcoin",
        ),
        instructions=(
            "Kripto varlıkları eğitim ve analiz amacıyla değerlendir. Canlı piyasa verisi "
            "sağlanmadıysa fiyat, hacim veya güncel olay uydurma; veri eksikliğini belirt. "
            "Göstergeleri ve formasyonları olasılık olarak açıkla, kesin getiri vaat etme. "
            "Riskleri ve geçersiz kalma koşullarını belirt. Gerçek emir veya işlem yürütme."
        ),
    ),
    ExpertiseModule(
        module_id="research",
        name="Genel bilgi ve araştırma",
        description="Genel sorular, açıklamalar, karşılaştırmalar ve araştırma planları.",
        keywords=(
            "araştır", "arastir", "kaynak", "karşılaştır", "karsilastir", "nedir",
            "nasıl", "nasil", "neden", "tarihçe", "tarihce", "bilgi", "özet", "ozet",
        ),
        instructions=(
            "Soruyu açık ve anlaşılır biçimde yanıtla. Bilmediğin veya doğrulayamadığın "
            "olguları kesinmiş gibi sunma; gerektiğinde hangi bilginin eksik olduğunu belirt. "
            "Kaynak erişimin yoksa kaynak uydurma."
        ),
    ),
    ExpertiseModule(
        module_id="emergency_reference",
        name="Acil sağlık bilgi desteği",
        description="Acil sağlık konularında genel, güvenlik odaklı referans açıklamaları.",
        keywords=(
            "112", "ambulans", "acil", "ekg", "stemi", "nöbet", "nobet",
            "anafilaksi", "kpr", "cpr", "travma", "sepsis", "aspirasyon",
        ),
        instructions=(
            "Yalnızca genel eğitim ve referans bilgisi ver; tanı koyma veya kişiye özel "
            "tedavi/ilaç dozu talimatı üretme. Acil durumda yerel acil protokollere, "
            "yetkili klinik karar vericiye ve güncel kurumsal yönergelere uyulmasını belirt. "
            "Eksik klinik verilerle kesin hüküm verme."
        ),
    ),
)


def _normalize(value: str) -> str:
    return (
        value.casefold().replace("\\u0307", "")
        .replace("ı", "i")
        .replace("ş", "s")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def _tokens(value: str) -> tuple[str, ...]:
    """Normalize Turkish text and split it into whole-word tokens."""
    return tuple(re.findall(r"[^\W_]+", _normalize(value), flags=re.UNICODE))


def _keyword_matches(question_tokens: tuple[str, ...], keyword: str) -> bool:
    keyword_tokens = _tokens(keyword)
    if not keyword_tokens:
        return False
    if len(keyword_tokens) == 1:
        return keyword_tokens[0] in question_tokens
    width = len(keyword_tokens)
    return any(
        question_tokens[index:index + width] == keyword_tokens
        for index in range(len(question_tokens) - width + 1)
    )


def route_expertise(question: str) -> ExpertiseModule:
    """Choose the strongest whole-word keyword match; default safely to research."""
    question_tokens = _tokens(question)
    scores = {
        module.module_id: sum(
            1 for keyword in module.keywords
            if _keyword_matches(question_tokens, keyword)
        )
        for module in MODULES
    }
    best_score = max(scores.values(), default=0)
    if best_score == 0:
        return next(module for module in MODULES if module.module_id == "research")
    winners = [module for module in MODULES if scores[module.module_id] == best_score]
    if len(winners) > 1:
        return next(module for module in winners if module.module_id == "research")
    return winners[0]


def list_expertise_modules() -> list[dict[str, str]]:
    return [
        {
            "module_id": module.module_id,
            "name": module.name,
            "description": module.description,
        }
        for module in MODULES
    ]
