from iris_ai.expertise import list_expertise_modules, route_expertise


def test_crypto_question_routes_to_crypto_module():
    assert route_expertise("Bitcoin grafiğinde RSI ve hacim analizi").module_id == "crypto_analysis"


def test_emergency_question_routes_to_reference_module():
    assert route_expertise("112 ambulans EKG STEMI").module_id == "emergency_reference"


def test_general_question_defaults_to_research():
    assert route_expertise("Fotosentez nasıl gerçekleşir?").module_id == "research"


def test_module_catalog_is_stable_and_descriptive():
    modules = list_expertise_modules()
    assert {item["module_id"] for item in modules} == {
        "crypto_analysis", "research", "emergency_reference"
    }
    assert all(item["name"] and item["description"] for item in modules)


def test_short_crypto_symbol_must_match_a_whole_word():
    assert route_expertise("Whether the theory is correct?").module_id == "research"


def test_emergency_keyword_must_not_match_inside_another_word():
    assert route_expertise("Acilen hazırlanmış genel bir metin").module_id == "research"


def test_turkish_case_and_diacritics_are_normalized():
    assert route_expertise("AMBULANS için EKG değerlendirmesi").module_id == "emergency_reference"


def test_unrelated_words_do_not_accidentally_trigger_crypto():
    assert route_expertise("Ethernet bağlantısı neden yavaş?").module_id == "research"
