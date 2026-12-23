"""Analiz listesi ve güvenli çalıştırma.

Tüm modüller burada baştan kayıtlı; yeni modül eklemek için kimsenin bu dosyaya
dokunması gerekmez. Bir modül hata verirse program çökmez, hata sonuç olarak döner.
"""
import importlib
import logging

from core.result import AnalysisResult, LoadedImage

ANALYSES = [
    # (modül, başlık)
    ("core.forgery_classic", "US2 · Klasik sahtecilik tespiti (ORB/SIFT/AKAZE)"),
    ("core.forgery_ai", "US3 · Yapay zekâ ile sahtecilik tespiti"),
    ("core.ai_origin", "US3 · AI üretim sinyali (ViT)"),
    ("core.metadata", "US4 · Dosyada AI etiketi"),
    ("core.people", "US5 · Kişi sayısı"),
    ("core.age", "US6 · Yaş tahmini"),
]

log = logging.getLogger(__name__)


def run(module_name: str, title: str, image: LoadedImage) -> AnalysisResult:
    try:
        return importlib.import_module(module_name).analyze(image)
    except NotImplementedError:
        return AnalysisResult(title=title, verdict="Bu analiz henüz hazır değil.")
    except Exception as e:  # çökme = -10 puan; her hatayı yakala
        log.exception("%s başarısız", module_name)
        return AnalysisResult(title=title, verdict="Analiz sırasında hata oluştu.", level="error",
                              details={"hata": f"{type(e).__name__}: {e}"})
