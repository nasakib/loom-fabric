from loom.clothos.text_answering import deterministic_exact_answer


def test_strawberry_r_count_exact_answer():
    assert deterministic_exact_answer("how many r's in strawberry") == "3"
    assert deterministic_exact_answer("How many rs in strawberry?") == "3"
    assert deterministic_exact_answer("how many letters r are in strawberry") == "3"
    assert deterministic_exact_answer("strawberry: how many r's") == "3"


def test_non_exact_prompt_falls_back_to_model():
    assert deterministic_exact_answer("what is strawberry") is None
