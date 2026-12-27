from iris_ai.voice import clean_voice_command, detect_wake_word


def test_wake_word_at_start_is_detected():
    result = detect_wake_word("IRIS, Bitcoin piyasasını analiz et")
    assert result.detected is True
    assert result.command == "Bitcoin piyasasını analiz et"


def test_wake_word_is_case_insensitive_and_accepts_punctuation():
    assert detect_wake_word("iris: merhaba").command == "merhaba"
    assert detect_wake_word("  Iris!  ").detected is True


def test_word_iris_inside_sentence_does_not_wake():
    assert detect_wake_word("Bugün IRIS hakkında konuşalım").detected is False


def test_command_cleanup_without_wake_word():
    assert clean_voice_command("  Bana   yardım et  ") == "Bana yardım et"
