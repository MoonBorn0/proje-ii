"""US3 - Yapay zekâ ile görüntü sahteciliği tespiti (en az 2 model).

Model gerekiyorsa bir kez yükleyip önbellekte tut (functools.lru_cache), ağırlıkları
bu modül kendisi indirir; ağırlık dosyalarını repoya koyma (models/ .gitignore'da).
"""
from core.result import AnalysisResult, LoadedImage


def analyze(image: LoadedImage) -> AnalysisResult:
    raise NotImplementedError
