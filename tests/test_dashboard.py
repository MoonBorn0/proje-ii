from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest
from core import registry
from core.result import AnalysisResult


def test_sample_controls_and_reset(monkeypatch):
    run = Mock(return_value=AnalysisResult("Test", "Test"))
    monkeypatch.setattr(registry, "run", run)
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app/main.py"), default_timeout=30)
    app.run()
    app.button[1].click().run()
    assert not app.exception and len(app.tabs) == 5
    app.radio[0].set_value("Bindirme").run()
    app.slider[1].set_value(30).run()
    app.selectbox[0].select("Viridis").run()
    assert not app.exception and run.call_count == len(registry.ANALYSES)
    app.radio[0].set_value("Ham ELA").run()
    assert not app.slider
    app.button[0].click().run()
    assert not app.exception and not app.tabs and len(app.button) == 5
