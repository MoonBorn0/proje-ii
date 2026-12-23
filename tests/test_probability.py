import pytest

from app.probability import percentage, probability_rows


@pytest.mark.parametrize("score, expected", [
    (0, "%0,00"), (0.0000206817, "< %0,01"), (0.000090875, "< %0,01"),
    (0.0001, "%0,01"), (0.41288, "%41,29"), (0.9999, "%99,99"),
    (0.99999, "> %99,99"), (1, "%100,00"),
])
def test_percentage(score, expected):
    assert percentage(score) == expected


def test_only_model_scores_are_formatted():
    scores = {"ELA-CNN sahte olasılığı": 0.00002, "ortalama": 0.00005, "test": {"F1": 0.9}}
    rows = probability_rows(scores)
    assert rows == {"ELA-CNN sahte olasılığı": "< %0,01", "ortalama": "< %0,01", "test": {"F1": 0.9}}
    assert scores["ortalama"] == 0.00005
