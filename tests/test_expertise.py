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
