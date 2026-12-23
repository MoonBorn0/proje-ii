"""US2 - SIFT, ORB, AKAZE ile görüntü sahteciliği tespiti.

Model/dedektör nesneleri functools.lru_cache ile bir kez oluşturulur (Singleton).
SURF patentli olduğu için kullanılmaz.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass

import cv2
import numpy as np

from core.result import AnalysisResult, LoadedImage

TITLE = "US2 · Klasik sahtecilik tespiti (ORB/SIFT/AKAZE)"
MAX_ANALYSIS_SIDE = 1000
MIN_IMAGE_SIDE = 16
MIN_CLUSTER_MATCHES = 4
MIN_SINGLE_ALGO_OVERRIDE = 20
MIN_AFFINE_INLIERS = 6
AKAZE_THRESHOLD = 0.0003  # varsayılan 0.001 küçük görüntülerde çok az anahtar nokta veriyor
MAX_OVERLAY_LINES_PER_ALGO = 120
PATCH_HALF = 7          # 15x15 yama doğrulama penceresi
MIN_PATCH_NCC = 0.84    # Kopyala-taşı yama benzerlik eşiği
MIN_PATCH_STD = 7.0     # Düz/tek renk yamaları ele
MIN_STRUCT_EIG = 10.0   # 2B köşe/doku zenginliği alt sınırı (1B çizgileri eler)
MIN_EIG_RATIO = 0.08    # lambda_min / lambda_max oranı (yatay/dikey şeritleri eler)
MAX_HESSIAN_EDGE_RATIO = 12.1  # SIFT edgeThreshold=10 eşdeğeri: (r+1)^2 / r
MAX_PATCH_COLOR_DIFF = 28.0    # Kaynak ve hedef yama arası ort. renk farkı sınırı

ALGO_COLORS: dict[str, tuple[int, int, int]] = {
    "SIFT": (0, 0, 255),      # Kırmızı (BGR)
    "ORB": (0, 200, 0),       # Yeşil (BGR)
    "AKAZE": (255, 140, 0),   # Turuncu/Mavi-ton (BGR)
}


@dataclass(frozen=True)
class _AlgoSpec:
    name: str
    norm_type: int
    ratio_thresh: float
    max_desc_dist: float
    exact_desc_dist: float


_ALGO_SPECS: tuple[_AlgoSpec, ...] = (
    _AlgoSpec("SIFT", cv2.NORM_L2, ratio_thresh=0.75, max_desc_dist=200.0, exact_desc_dist=45.0),
    _AlgoSpec("ORB", cv2.NORM_HAMMING, ratio_thresh=0.72, max_desc_dist=38.0, exact_desc_dist=8.0),
    _AlgoSpec("AKAZE", cv2.NORM_HAMMING, ratio_thresh=0.72, max_desc_dist=42.0, exact_desc_dist=8.0),
)


class _FallbackAKAZE:
    """OpenCV 5+ sürümlerinde yerleşik AKAZE yoksa doğrusal olmayan ölçek uzayı
    (Perona-Malik difüzyonu + Hessian anahtar noktası + M-LDB ikili betimleyici) uygular."""

    def __init__(self, nfeatures: int = 1500) -> None:
        self.nfeatures = nfeatures
        rng = np.random.default_rng(2026)
        self._pair_a = rng.integers(0, 48, size=256)
        self._pair_b = (self._pair_a + rng.integers(1, 48, size=256)) % 48

    @staticmethod
    def _nonlinear_diffuse(img: np.ndarray, steps: int = 3) -> np.ndarray:
        cur = img.astype(np.float32)
        for _ in range(steps):
            gx = cv2.Sobel(cur, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(cur, cv2.CV_32F, 0, 1, ksize=3)
            grad_sq = gx * gx + gy * gy
            k = max(float(np.percentile(grad_sq, 70)), 1e-4)
            cond = np.exp(-grad_sq / k)
            lap = cv2.Laplacian(cur, cv2.CV_32F, ksize=3)
            cur = cur + 0.15 * cond * lap
        return cur

    def detectAndCompute(
        self, gray: np.ndarray, _mask: np.ndarray | None = None
    ) -> tuple[list[cv2.KeyPoint], np.ndarray | None]:
        h, w = gray.shape[:2]
        if h < 32 or w < 32:
            return [], None

        diffused = self._nonlinear_diffuse(gray, steps=3)
        gx = cv2.Sobel(diffused, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(diffused, cv2.CV_32F, 0, 1, ksize=3)
        lxx = cv2.Sobel(diffused, cv2.CV_32F, 2, 0, ksize=3)
        lyy = cv2.Sobel(diffused, cv2.CV_32F, 0, 2, ksize=3)
        lxy = cv2.Sobel(diffused, cv2.CV_32F, 1, 1, ksize=3)
        det_h = lxx * lyy - lxy * lxy
        trace_h = lxx + lyy
        # SIFT tarzı kenar/şerit eleme: 1B çizgilerdeki sahte noktaları eler
        not_edge = (det_h > 0) & ((trace_h * trace_h) < (MAX_HESSIAN_EDGE_RATIO * det_h))

        margin = 14
        dilated = cv2.dilate(det_h, np.ones((7, 7), dtype=np.uint8))
        pos_vals = det_h[margin : h - margin, margin : w - margin]
        thresh = max(float(np.percentile(pos_vals, 90)), 1.0)
        is_max = (det_h == dilated) & (det_h > thresh) & not_edge
        is_max[:margin, :] = False
        is_max[h - margin :, :] = False
        is_max[:, :margin] = False
        is_max[:, w - margin :] = False

        ys, xs = np.nonzero(is_max)
        if len(xs) == 0:
            return [], None

        responses = det_h[ys, xs]
        if len(responses) > self.nfeatures:
            top_idx = np.argpartition(responses, -self.nfeatures)[-self.nfeatures :]
            ys, xs, responses = ys[top_idx], xs[top_idx], responses[top_idx]

        n = len(xs)
        feats = np.empty((n, 48), dtype=np.float32)
        for idx in range(n):
            y0, x0 = int(ys[idx]) - 12, int(xs[idx]) - 12
            feats[idx, 0:16] = diffused[y0 : y0 + 24, x0 : x0 + 24].reshape(4, 6, 4, 6).mean(axis=(1, 3)).ravel()
            feats[idx, 16:32] = gx[y0 : y0 + 24, x0 : x0 + 24].reshape(4, 6, 4, 6).mean(axis=(1, 3)).ravel()
            feats[idx, 32:48] = gy[y0 : y0 + 24, x0 : x0 + 24].reshape(4, 6, 4, 6).mean(axis=(1, 3)).ravel()

        bits = (feats[:, self._pair_a] > feats[:, self._pair_b]).astype(np.uint8)
        descriptors = np.packbits(bits, axis=1)
        keypoints = [
            cv2.KeyPoint(float(x), float(y), 12.0, response=float(resp))
            for x, y, resp in zip(xs, ys, responses)
        ]
        return keypoints, descriptors


@functools.lru_cache(maxsize=1)
def _get_detectors() -> dict[str, object]:
    """Dedektörleri bir kez oluşturup önbellekte tutar (Singleton)."""
    akaze_factory = getattr(cv2, "AKAZE_create", None)
    akaze_detector = akaze_factory(threshold=AKAZE_THRESHOLD) if callable(akaze_factory) else _FallbackAKAZE()
    return {
        "SIFT": cv2.SIFT_create(nfeatures=2000, contrastThreshold=0.025),
        "ORB": cv2.ORB_create(nfeatures=2000),
        "AKAZE": akaze_detector,
    }


def _prepare_analysis_images(bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Görüntüyü gri tona çevirir ve çok büyükse hem gri hem BGR sürümünü orantılı küçültür."""
    h, w = bgr.shape[:2]
    max_side = max(h, w)
    if max_side <= MAX_ANALYSIS_SIDE:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        return gray, bgr, 1.0, 1.0
    scale = MAX_ANALYSIS_SIDE / float(max_side)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized_bgr = cv2.resize(bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized_bgr, cv2.COLOR_BGR2GRAY)
    return gray, resized_bgr, w / float(new_w), h / float(new_h)


def _effective_thresholds(spec: _AlgoSpec, descriptors: np.ndarray) -> tuple[float, float]:
    """İkili betimleyici uzunluğuna göre (ör. OpenCV 4 AKAZE 61 bayt vs 32 bayt) eşikleri ölçekler."""
    if spec.norm_type == cv2.NORM_HAMMING and descriptors.ndim == 2 and descriptors.shape[1] > 32:
        factor = descriptors.shape[1] / 32.0
        return spec.max_desc_dist * factor, spec.exact_desc_dist * factor
    return spec.max_desc_dist, spec.exact_desc_dist


def _find_candidate_pairs(
    keypoints: tuple[cv2.KeyPoint, ...] | list[cv2.KeyPoint],
    descriptors: np.ndarray,
    spec: _AlgoSpec,
    min_spatial_dist: float,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Öz-eşleştirme yapar, kendine ve yakına düşen eşleşmeleri eler."""
    n_kp = len(keypoints)
    if n_kp < 4 or descriptors is None or len(descriptors) < 4:
        return []

    max_dist, exact_dist = _effective_thresholds(spec, descriptors)
    k = min(6, n_kp)
    matcher = cv2.BFMatcher(spec.norm_type)
    knn_matches = matcher.knnMatch(descriptors, descriptors, k=k)

    pts = np.array([kp.pt for kp in keypoints], dtype=np.float32)
    seen: set[tuple[int, int]] = set()
    pairs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    for match_group in knn_matches:
        distant: list[cv2.DMatch] = []
        for m in match_group:
            if m.queryIdx == m.trainIdx:
                continue
            p_q = pts[m.queryIdx]
            p_t = pts[m.trainIdx]
            if math.hypot(float(p_q[0] - p_t[0]), float(p_q[1] - p_t[1])) >= min_spatial_dist:
                distant.append(m)
            if len(distant) == 2:
                break

        if not distant:
            continue

        best = distant[0]
        is_exact = best.distance <= exact_dist
        passes_ratio = (
            len(distant) >= 2
            and best.distance <= max_dist
            and best.distance < spec.ratio_thresh * distant[1].distance
        )
        if not (is_exact or passes_ratio):
            continue

        a, b = (best.queryIdx, best.trainIdx) if best.queryIdx < best.trainIdx else (best.trainIdx, best.queryIdx)
        if (a, b) in seen:
            continue
        seen.add((a, b))
        pairs.append(((float(pts[a][0]), float(pts[a][1])), (float(pts[b][0]), float(pts[b][1]))))

    return pairs


def _canonicalize_pair(
    p1: tuple[float, float], p2: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float], float, float]:
    """Yer değiştirme vektörünü tutarlı yöne (dx > 0 veya dx == 0, dy > 0) normalize eder."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    if dx < 0 or (dx == 0 and dy < 0):
        return p2, p1, -dx, -dy
    return p1, p2, dx, dy


def _has_2d_texture(patch_gray: np.ndarray) -> bool:
    """Yamanın 1B şerit/kenar değil gerçek 2B doku içerdiğini yapı tensörüyle doğrular."""
    gx = cv2.Sobel(patch_gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(patch_gray, cv2.CV_32F, 0, 1, ksize=3)
    sxx = float((gx * gx).mean())
    syy = float((gy * gy).mean())
    sxy = float((gx * gy).mean())
    trace = sxx + syy
    disc = math.sqrt(max(0.0, (sxx - syy) ** 2 + 4.0 * sxy * sxy))
    eig_max = 0.5 * (trace + disc)
    eig_min = 0.5 * (trace - disc)
    if eig_max < 1e-6:
        return False
    return eig_min >= MIN_STRUCT_EIG and (eig_min / eig_max) >= MIN_EIG_RATIO


def _verify_patch_ncc(
    gray_f: np.ndarray,
    bgr_f: np.ndarray,
    p1: tuple[float, float],
    p2: tuple[float, float],
) -> bool:
    """İki anahtar nokta çevresindeki 15x15 yamaların 2B doku, ±1px hizalı NCC ve renk benzerliğini doğrular."""
    h, w = gray_f.shape[:2]
    x1, y1 = int(round(p1[0])), int(round(p1[1]))
    x2, y2 = int(round(p2[0])), int(round(p2[1]))
    r = PATCH_HALF
    search = r + 1  # Yeniden boyutlandırma/JPEG yarım piksel kaymasına tolerans (±1 px)
    if not (r <= x1 < w - r and r <= y1 < h - r and search <= x2 < w - search and search <= y2 < h - search):
        return False

    patch1 = gray_f[y1 - r : y1 + r + 1, x1 - r : x1 + r + 1]
    patch2 = gray_f[y2 - r : y2 + r + 1, x2 - r : x2 + r + 1]
    if float(patch1.std()) < MIN_PATCH_STD or float(patch2.std()) < MIN_PATCH_STD:
        return False
    if not (_has_2d_texture(patch1) and _has_2d_texture(patch2)):
        return False

    win2 = gray_f[y2 - search : y2 + search + 1, x2 - search : x2 + search + 1]
    ncc = float(cv2.matchTemplate(win2, patch1, cv2.TM_CCOEFF_NORMED).max())
    if ncc < MIN_PATCH_NCC:
        return False

    c1 = bgr_f[y1 - r : y1 + r + 1, x1 - r : x1 + r + 1].mean(axis=(0, 1))
    c2 = bgr_f[y2 - r : y2 + r + 1, x2 - r : x2 + r + 1].mean(axis=(0, 1))
    if float(np.max(np.abs(c1 - c2))) > MAX_PATCH_COLOR_DIFF:
        return False
    return True


def _bbox_overlap_ratio(src_pts: np.ndarray, dst_pts: np.ndarray) -> float:
    """Kaynak ve hedef nokta kümelerinin sınırlayıcı kutu örtüşme oranını döndürür."""
    sx0, sy0 = float(src_pts[:, 0].min()), float(src_pts[:, 1].min())
    sx1, sy1 = float(src_pts[:, 0].max()), float(src_pts[:, 1].max())
    dx0, dy0 = float(dst_pts[:, 0].min()), float(dst_pts[:, 1].min())
    dx1, dy1 = float(dst_pts[:, 0].max()), float(dst_pts[:, 1].max())

    inter_w = max(0.0, min(sx1, dx1) - max(sx0, dx0))
    inter_h = max(0.0, min(sy1, dy1) - max(sy0, dy0))
    inter_area = inter_w * inter_h
    src_area = max(1.0, (sx1 - sx0) * (sy1 - sy0))
    dst_area = max(1.0, (dx1 - dx0) * (dy1 - dy0))
    return inter_area / min(src_area, dst_area)


def _cluster_by_shift(
    pairs: list[tuple[tuple[float, float], tuple[float, float]]],
    gray_f: np.ndarray,
    bgr_f: np.ndarray,
    shift_tol: float,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Zincirleme olmadan sıkı kaydırma vektörü kümeleri + yama benzerliği (NCC) ile kopyala-taşı bulur."""
    if len(pairs) < MIN_CLUSTER_MATCHES:
        return []

    canonical = [_canonicalize_pair(p1, p2) for p1, p2 in pairs]
    shifts = np.array([(c[2], c[3]) for c in canonical], dtype=np.float32)

    diff = shifts[:, None, :] - shifts[None, :, :]
    dists = np.hypot(diff[:, :, 0], diff[:, :, 1])
    neighbors_mask = dists <= shift_tol

    # En yoğun kaydırma merkezlerinden başlayarak zincirlemesiz kümeler çıkar
    used = np.zeros(len(canonical), dtype=bool)
    kept: list[tuple[tuple[float, float], tuple[float, float]]] = []

    while True:
        counts = (neighbors_mask & (~used)[None, :]).sum(axis=1)
        counts[used] = 0
        best_idx = int(np.argmax(counts))
        if counts[best_idx] < MIN_CLUSTER_MATCHES:
            break

        members = np.flatnonzero(neighbors_mask[best_idx] & (~used))
        used[members] = True

        verified = [
            (canonical[int(i)][0], canonical[int(i)][1])
            for i in members
            if _verify_patch_ncc(gray_f, bgr_f, canonical[int(i)][0], canonical[int(i)][1])
        ]
        if len(verified) < MIN_CLUSTER_MATCHES:
            continue

        src_pts = np.array([p[0] for p in verified], dtype=np.float32)
        dst_pts = np.array([p[1] for p in verified], dtype=np.float32)
        spread = float(np.ptp(src_pts[:, 0]) + np.ptp(src_pts[:, 1]))
        # Tekrarlayan periyodik dokular (jaluzi, tuğla, şeritli duvar) yüksek örtüşme üretir; ele
        if spread >= 10.0 and _bbox_overlap_ratio(src_pts, dst_pts) <= 0.55:
            kept.extend(verified)

    return kept


def _verify_affine_ransac(
    pairs: list[tuple[tuple[float, float], tuple[float, float]]],
    gray_f: np.ndarray,
    min_spatial_dist: float,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Döndürülmüş/ölçeklenmiş kopyala-taşı için RANSAC afin + yama benzerliği doğrulaması."""
    if len(pairs) < MIN_AFFINE_INLIERS:
        return []

    canonical = [_canonicalize_pair(p1, p2) for p1, p2 in pairs]
    src = np.array([c[0] for c in canonical], dtype=np.float32)
    dst = np.array([c[1] for c in canonical], dtype=np.float32)

    matrix, inliers = cv2.estimateAffinePartial2D(
        src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.5, maxIters=1000
    )
    if matrix is None or inliers is None:
        return []

    inlier_mask = inliers.ravel().astype(bool)
    inlier_count = int(inlier_mask.sum())
    if inlier_count < MIN_AFFINE_INLIERS or (inlier_count / len(canonical)) < 0.30:
        return []

    scale = math.hypot(float(matrix[0, 0]), float(matrix[0, 1]))
    if not (0.6 <= scale <= 1.7):
        return []

    inlier_src = src[inlier_mask]
    inlier_dst = dst[inlier_mask]
    spread = float(np.ptp(inlier_src[:, 0]) + np.ptp(inlier_src[:, 1]))
    median_shift = float(np.median(np.hypot(inlier_dst[:, 0] - inlier_src[:, 0], inlier_dst[:, 1] - inlier_src[:, 1])))
    if spread < 14.0 or median_shift < min_spatial_dist:
        return []

    # Afin dönüşüm altında kaynak yamaları hedefle NCC ile doğrula (sahte pozitifleri eler)
    warped = cv2.warpAffine(gray_f, matrix, (gray_f.shape[1], gray_f.shape[0]))
    verified: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for i in range(len(canonical)):
        if not inlier_mask[i]:
            continue
        p_src, p_dst = canonical[i][0], canonical[i][1]
        if _verify_patch_ncc_two_images(warped, gray_f, p_dst, p_dst):
            verified.append((p_src, p_dst))

    if len(verified) < MIN_AFFINE_INLIERS:
        return []
    ver_src = np.array([p[0] for p in verified], dtype=np.float32)
    ver_dst = np.array([p[1] for p in verified], dtype=np.float32)
    if _bbox_overlap_ratio(ver_src, ver_dst) > 0.55:
        return []
    return verified


def _verify_patch_ncc_two_images(
    img_a: np.ndarray,
    img_b: np.ndarray,
    p_a: tuple[float, float],
    p_b: tuple[float, float],
) -> bool:
    """İki görüntüdeki ilgili noktalar çevresindeki 15x15 yamaların NCC benzerliğini ölçer."""
    h, w = img_a.shape[:2]
    xa, ya = int(round(p_a[0])), int(round(p_a[1]))
    xb, yb = int(round(p_b[0])), int(round(p_b[1]))
    r = PATCH_HALF
    if not (r <= xa < w - r and r <= ya < h - r and r <= xb < w - r and r <= yb < h - r):
        return False

    patch_a = img_a[ya - r : ya + r + 1, xa - r : xa + r + 1]
    patch_b = img_b[yb - r : yb + r + 1, xb - r : xb + r + 1]
    std_a = float(patch_a.std())
    std_b = float(patch_b.std())
    if std_a < MIN_PATCH_STD or std_b < MIN_PATCH_STD:
        return False
    if not (_has_2d_texture(patch_a) and _has_2d_texture(patch_b)):
        return False

    ncc = float(((patch_a - patch_a.mean()) * (patch_b - patch_b.mean())).mean() / (std_a * std_b))
    return ncc >= MIN_PATCH_NCC


def _run_algorithm(
    gray: np.ndarray,
    gray_f: np.ndarray,
    bgr_f: np.ndarray,
    detector: object,
    spec: _AlgoSpec,
    min_spatial_dist: float,
    shift_tol: float,
) -> tuple[dict, list[tuple[tuple[float, float], tuple[float, float]]]]:
    """Tek bir algoritma (SIFT/ORB/AKAZE) için analiz çalıştırır."""
    keypoints, descriptors = detector.detectAndCompute(gray, None)
    n_kp = len(keypoints) if keypoints is not None else 0
    if n_kp < 4 or descriptors is None:
        return (
            {
                "anahtar_nokta": n_kp,
                "aday_eslesme": 0,
                "supheli_eslesme": 0,
                "suphe": False,
            },
            [],
        )

    candidates = _find_candidate_pairs(keypoints, descriptors, spec, min_spatial_dist)
    suspicious = _cluster_by_shift(candidates, gray_f, bgr_f, shift_tol)
    if len(suspicious) < MIN_CLUSTER_MATCHES and len(candidates) >= MIN_AFFINE_INLIERS:
        suspicious = _verify_affine_ransac(candidates, gray_f, min_spatial_dist)

    is_suspicious = len(suspicious) >= MIN_CLUSTER_MATCHES
    summary = {
        "anahtar_nokta": n_kp,
        "aday_eslesme": len(candidates),
        "supheli_eslesme": len(suspicious),
        "suphe": is_suspicious,
    }
    return summary, suspicious if is_suspicious else []


def _draw_overlay(
    bgr: np.ndarray,
    algo_pairs: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]],
    scale_x: float,
    scale_y: float,
) -> np.ndarray:
    """Şüpheli eşleşmeleri orijinal BGR görüntü üzerinde çizgi ve noktalarla işaretler."""
    canvas = bgr.copy()
    h, w = canvas.shape[:2]
    thickness = max(1, min(3, int(round(max(h, w) / 400.0))))
    radius = max(3, thickness * 2)

    for algo_name, pairs in algo_pairs.items():
        if not pairs:
            continue
        color = ALGO_COLORS.get(algo_name, (0, 0, 255))
        step = max(1, len(pairs) // MAX_OVERLAY_LINES_PER_ALGO)
        for p1, p2 in pairs[::step][:MAX_OVERLAY_LINES_PER_ALGO]:
            pt1 = (int(round(p1[0] * scale_x)), int(round(p1[1] * scale_y)))
            pt2 = (int(round(p2[0] * scale_x)), int(round(p2[1] * scale_y)))
            cv2.line(canvas, pt1, pt2, color, thickness, cv2.LINE_AA)
            cv2.circle(canvas, pt1, radius, color, -1, cv2.LINE_AA)
            cv2.circle(canvas, pt2, radius, color, -1, cv2.LINE_AA)

    if h >= 80 and w >= 180:
        box_w = min(210, w - 10)
        box_h = 74
        roi = canvas[6 : 6 + box_h, 6 : 6 + box_w]
        overlay_box = np.zeros_like(roi)
        cv2.addWeighted(overlay_box, 0.65, roi, 0.35, 0, dst=roi)
        for idx, spec in enumerate(_ALGO_SPECS):
            count = len(algo_pairs.get(spec.name, []))
            y = 24 + idx * 20
            color = ALGO_COLORS[spec.name]
            cv2.circle(canvas, (18, y - 4), 5, color, -1, cv2.LINE_AA)
            cv2.putText(
                canvas,
                f"{spec.name}: {count} eslesme",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

    return canvas


def _compute_confidence(algo_results: dict[str, dict]) -> float:
    """Algoritma uzlaşısı ve eşleşme sayısından 0-1 arası güven skoru hesaplar."""
    flagged = [r for r in algo_results.values() if r["suphe"]]
    if not flagged:
        return 0.0
    total_matches = sum(r["supheli_eslesme"] for r in flagged)
    agreement_bonus = 0.45 + 0.15 * len(flagged)
    match_bonus = min(0.09, total_matches / 300.0)
    return round(min(0.99, agreement_bonus + match_bonus), 2)


def analyze(image: LoadedImage) -> AnalysisResult:
    """SIFT, ORB ve AKAZE ile kopyala-taşı (copy-move) sahtecilik analizi yapar."""
    if image.bgr is None or image.bgr.ndim != 3:
        return AnalysisResult(
            title=TITLE,
            verdict="Temiz (analiz edilebilir görüntü verisi yok)",
            level="ok",
            score=0.0,
            details={"algoritmalar": {}, "toplam_supheli_eslesme": 0, "suphe_tespit_eden_algoritmalar": []},
        )

    h_orig, w_orig = image.bgr.shape[:2]
    if h_orig < MIN_IMAGE_SIDE or w_orig < MIN_IMAGE_SIDE:
        empty_algos = {
            spec.name: {"anahtar_nokta": 0, "aday_eslesme": 0, "supheli_eslesme": 0, "suphe": False}
            for spec in _ALGO_SPECS
        }
        return AnalysisResult(
            title=TITLE,
            verdict="Temiz (görüntü klasik öznitelik analizi için çok küçük)",
            level="ok",
            score=0.0,
            details={
                "algoritmalar": empty_algos,
                "toplam_supheli_eslesme": 0,
                "suphe_tespit_eden_algoritmalar": [],
            },
        )

    gray, resized_bgr, scale_x, scale_y = _prepare_analysis_images(image.bgr)
    gray_f = gray.astype(np.float32)
    bgr_f = resized_bgr.astype(np.float32)
    h, w = gray.shape[:2]
    max_dim = float(max(h, w))
    min_spatial_dist = max(15.0, 0.04 * max_dim)
    shift_tol = max(6.0, 0.015 * max_dim)

    detectors = _get_detectors()
    algo_results: dict[str, dict] = {}
    algo_pairs: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]] = {}

    for spec in _ALGO_SPECS:
        summary, pairs = _run_algorithm(
            gray, gray_f, bgr_f, detectors[spec.name], spec, min_spatial_dist, shift_tol
        )
        algo_results[spec.name] = summary
        algo_pairs[spec.name] = pairs

    flagged_names = [name for name, res in algo_results.items() if res["suphe"]]
    total_suspicious = sum(res["supheli_eslesme"] for res in algo_results.values())
    max_single_algo = max((res["supheli_eslesme"] for res in algo_results.values()), default=0)

    # Uzlaşı kuralı: en az 2 algoritma aynı fikirdeyse veya tek algoritma çok güçlü (>=20) iz bulduysa şüphe ver
    is_forged = len(flagged_names) >= 2 or max_single_algo >= MIN_SINGLE_ALGO_OVERRIDE
    score = _compute_confidence(algo_results) if is_forged else 0.0

    if is_forged:
        verdict = f"Sahtecilik şüphesi var ({', '.join(flagged_names)} kopyala-taşı izi buldu)"
        overlay = _draw_overlay(image.bgr, algo_pairs, scale_x, scale_y)
    else:
        verdict = "Temiz (kopyala-taşı izi tespit edilmedi)"
        overlay = None

    return AnalysisResult(
        title=TITLE,
        verdict=verdict,
        score=score,
        level="warn" if is_forged else "ok",
        details={
            "algoritmalar": algo_results,
            "toplam_supheli_eslesme": total_suspicious,
            "suphe_tespit_eden_algoritmalar": flagged_names if is_forged else [],
        },
        overlay=overlay,
    )
