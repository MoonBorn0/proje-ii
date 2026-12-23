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
    assert not app.exception and len(app.tabs) == 6
    app.radio[0].set_value("Bindirme").run()
    app.slider[1].set_value(30).run()
    app.selectbox[0].select("Viridis").run()
    assert not app.exception and run.call_count == len(registry.ANALYSES)
    app.radio[0].set_value("Ham ELA").run()
    assert not app.slider
    app.button[0].click().run()
    assert not app.exception and not app.tabs and len(app.button) == 5


def test_invalid_upload_can_be_reset():
    from io import BytesIO

    app = AppTest.from_file(str(Path(__file__).parents[1] / "app/main.py"))
    invalid = BytesIO(b"not a photo")
    invalid.name = "broken.jpg"
    app.session_state["active_file"] = invalid
    app.run()
    assert app.error and not app.exception and not app.tabs
    app.button[0].click().run()
    assert not app.error and not app.exception and len(app.button) == 5


def test_service_reports_each_module_in_order(monkeypatch):
    from app.services import analysis_service

    path = Path(__file__).parents[1] / "app/samples/temiz_foto.jpg"
    result = AnalysisResult("Test", "Test")
    monkeypatch.setattr(analysis_service, "analyze_cached", Mock(return_value=result))
    events = []
    image, results = analysis_service.analyze(
        path.read_bytes(), path.name, lambda *event: events.append(event))
    modules = [module for module, _ in registry.ANALYSES]
    assert image.name == path.name
    assert list(results) == modules
    assert events == [(i, len(modules), module) for i, module in enumerate(modules)]


def test_temporary_failure_is_not_cached(monkeypatch):
    from app.services import analysis_service as service

    path = Path(__file__).parents[1] / "app/samples/temiz_foto.jpg"
    failure = AnalysisResult("Test", "Geçici hata", level="error")
    success = AnalysisResult("Test", "Hazır", level="ok")
    run = Mock(side_effect=[failure, success])
    monkeypatch.setattr(registry, "ANALYSES", [("test.retry", "Test")])
    monkeypatch.setattr(registry, "run", run)
    service.analyze_cached.clear()
    for level in ("error", "ok", "ok"):
        _, results = service.analyze(path.read_bytes(), path.name, lambda *_: None)
        assert results["test.retry"].level == level
    assert run.call_count == 2
