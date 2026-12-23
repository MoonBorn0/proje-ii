from pathlib import Path

from streamlit.testing.v1 import AppTest

from core import registry
from core.result import AnalysisResult


def test_origin_scores_in_summary_and_detail(monkeypatch):
    def run(module, title, image):
        details = {"tam görüntü": .8834, "merkez kesiti": .9965} if module == "core.ai_origin" else {}
        return AnalysisResult(title, "Test", details=details)

    monkeypatch.setattr(registry, "ANALYSES", [
        (name, "ViT özet testi" if name == "core.ai_origin" else title)
        for name, title in registry.ANALYSES
    ])
    monkeypatch.setattr(registry, "run", run)
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app/main.py"), default_timeout=30)
    app.run()
    app.button[1].click().run()
    assert not app.exception
    scores = [item.proto.text for item in app.get("progress")]
    for label in ("Tam görüntü · AI skoru %88,34", "Merkez (224 × 224) · AI skoru %99,65"):
        assert scores.count(label) == 2
