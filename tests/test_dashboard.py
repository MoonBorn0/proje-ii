from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest
from app.views import home
from core import registry
from core.result import AnalysisResult


def test_sample_controls_and_reset(monkeypatch):
    run = Mock(return_value=AnalysisResult("Test", "Test"))
    monkeypatch.setattr(registry, "run", run)
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app/main.py"), default_timeout=30)
    app.run()
    app.button[1].click().run()
    assert not app.exception and len(app.tabs) == 6
    app.button[0].click().run()
    assert not app.exception and not app.tabs and len(app.button) == len(home.samples())


def test_invalid_upload_can_be_reset():
    from io import BytesIO

    app = AppTest.from_file(str(Path(__file__).parents[1] / "app/main.py"))
    invalid = BytesIO(b"not a photo")
    invalid.name = "broken.jpg"
    app.session_state["active_file"] = invalid
    app.run()
    assert app.error and not app.exception and not app.tabs
    app.button[0].click().run()
    assert not app.error and not app.exception and len(app.button) == len(home.samples())


def test_local_samples_are_listed_after_the_built_in_ones(monkeypatch, tmp_path):
    monkeypatch.setattr(home, "SAMPLES", tmp_path)
    assert home.samples() == home.SAMPLE_NAMES
    (tmp_path / "yerel").mkdir()
    (tmp_path / "yerel" / "Film karesi.jpg").touch()
    assert list(home.samples().items())[-1] == ("yerel/Film karesi.jpg", "Film karesi")
