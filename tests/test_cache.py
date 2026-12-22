from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest
from core import registry
from core.result import AnalysisResult


def test_temporary_failure_is_not_cached(monkeypatch):
    from app import cache as service

    path = Path(__file__).parents[1] / "app/samples/temiz_foto.jpg"
    failure = AnalysisResult("Test", "Geçici hata", level="error")
    success = AnalysisResult("Test", "Hazır", level="ok")
    run = Mock(side_effect=[failure, success])
    monkeypatch.setattr(registry, "ANALYSES", [("test.retry", "Test")])
    monkeypatch.setattr(registry, "run", run)
    service.analyze_cached.clear()
    for level in ("error", "ok", "ok"):
        result = service.cached_result(path.read_bytes(), path.name, "test.retry", "Test")
        assert result.level == level
    assert run.call_count == 2
