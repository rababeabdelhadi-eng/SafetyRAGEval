from src.qa import clean_answer


def test_fullwidth_citations_are_normalized():
    assert clean_answer("The value is 45 kΩ【1】.") == "The value is 45 kΩ[1]."


def test_special_hyphen_and_spaces_are_normalized():
    assert clean_answer("pull\u2011up is 1200\u202fmA") == "pull-up is 1200 mA"


def test_plain_text_is_unchanged():
    assert clean_answer("Not found in the provided documents.") == "Not found in the provided documents."
