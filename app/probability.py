"""Model skorlarını yalnızca sunum sırasında yüzdeye çevir."""


def percentage(score: float) -> str:
    if 0 < score < 0.0001:
        return "< %0,01"
    if 0.9999 < score < 1:
        return "> %99,99"
    return f"%{score * 100:.2f}".replace(".", ",")


def probability_rows(details: dict) -> dict:
    return {
        key: percentage(value) if key == "ortalama" or key.endswith(" sahte olasılığı") else value
        for key, value in details.items()
    }
