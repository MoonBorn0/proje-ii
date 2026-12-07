"""US6 - Görüntüdeki kişilerin yaşı.

Model gerekiyorsa bir kez yükleyip önbellekte tut (functools.lru_cache), ağırlıkları
bu modül kendisi indirir; ağırlık dosyalarını repoya koyma (models/ .gitignore'da).
"""
from core.result import AnalysisResult, LoadedImage


def analyze(image: LoadedImage) -> AnalysisResult:
    raise NotImplementedError
