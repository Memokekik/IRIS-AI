from iris_ai.identity import IRIS_IDENTITY, SYSTEM_IDENTITY


def test_iris_identity_is_explicit_and_truthful():
    assert IRIS_IDENTITY["name"] == "IRIS"
    assert "veri uydurma" in " ".join(IRIS_IDENTITY["principles"])
    assert "kopyası" in SYSTEM_IDENTITY
    assert "model eğitimi" in SYSTEM_IDENTITY
