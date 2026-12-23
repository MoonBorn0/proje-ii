from app.services.analysis_service import analyze
from core import registry


def test_module_order():
    events = []
    results = analyze(b"", "test", lambda raw, name, module, title: title,
                      lambda i, total, module: events.append(module))
    assert results == list(registry.ANALYSES)
    assert events == [module for module, title in registry.ANALYSES]
