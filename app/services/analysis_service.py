from core import registry


def analyze(raw, name, analyze_cached, on_progress):
    results = []
    total = len(registry.ANALYSES)
    for index, (module, title) in enumerate(registry.ANALYSES):
        on_progress(index, total, module)
        results.append((module, analyze_cached(raw, name, module, title)))
    return results
