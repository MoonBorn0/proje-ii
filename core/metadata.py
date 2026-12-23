"""US4 - Dosya yapısında AI etiketi var mı.

image.raw (ham dosya baytları) üzerinden EXIF, XMP, C2PA, PNG metin parçaları
ve JPEG yorum alanlarını tarayarak AI üretim etiketlerini konumlarıyla raporlar.
"""
from __future__ import annotations

import io
import json
import re
import struct
import zlib
from typing import Any

from PIL import Image, UnidentifiedImageError

from core.result import AnalysisResult, LoadedImage

TITLE = "US4 · Dosyada AI etiketi"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
MAX_ZLIB_BYTES = 2 * 1024 * 1024
MAX_VALUE_PREVIEW = 200

# C2PA JUMBF manifest store UUID (d8fec3d6-1b0e-483c-9297-5828877ec481)
C2PA_JUMBF_UUID = bytes.fromhex("d8fec3d61b0e483c92975828877ec481")

# IPTC / C2PA standart yapay zekâ kaynak türleri (kelime sınırı ile)
AI_DIGITAL_SOURCE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(rf"\b{name}\b", re.IGNORECASE))
    for name in (
        "trainedAlgorithmicMedia",
        "compositeWithTrainedAlgorithmicMedia",
        "algorithmicMedia",
        "trainedAlgorithmicData",
    )
)

# Bilinen AI görüntü üreticileri (kelime sınırı ile eşleştirilir)
AI_GENERATOR_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        ("Midjourney", r"\bmidjourney\b"),
        ("DALL-E", r"\bdall[\s\-·]?e\b"),
        ("OpenAI / ChatGPT", r"\b(?:openai|chatgpt|gpt-image)\b"),
        ("Stable Diffusion", r"\b(?:stable[\s\-_]?diffusion|automatic1111|a1111|sdxl|sd[\s\-_]?webui)\b"),
        ("ComfyUI", r"\bcomfyui\b"),
        ("InvokeAI", r"\binvokeai\b"),
        ("NovelAI", r"\bnovelai\b"),
        ("Adobe Firefly", r"\badobe\s+firefly\b"),
        ("Google Imagen / Gemini", r"\b(?:google\s+imagen|imagen\s*\d|made\s+with\s+google\s+ai|gemini\s+ai|synthid)\b"),
        ("Flux / Black Forest Labs", r"\b(?:black\s+forest\s+labs|flux[\.\-\s]?(?:1|dev|pro|schnell))\b"),
        ("Leonardo.ai", r"\bleonardo\.?ai\b"),
        ("Ideogram", r"\bideogram\b"),
        ("Recraft", r"\brecraft\b"),
        ("Playground AI", r"\bplayground\s*ai\b"),
        ("Bing Image Creator / Microsoft Designer", r"\b(?:bing\s+image\s+creator|microsoft\s+designer)\b"),
        ("Stability AI / DreamStudio", r"\b(?:stability\.?\s*ai|dreamstudio)\b"),
        ("Craiyon", r"\bcraiyon\b"),
        ("NightCafe", r"\bnightcafe\b"),
        ("Runway", r"\brunwayml\b"),
        ("Meta AI", r"\bimagine\s+with\s+meta\s+ai\b"),
        ("Grok Imagine", r"\bgrok\s+imagine\b"),
        ("Hugging Face Diffusers", r"\bhugging[\s\-]?face[\s\-]+diffusers\b"),
    )
)

_EXIF_TEXT_TAGS: dict[int, str] = {
    11: "ProcessingSoftware",
    270: "ImageDescription",
    271: "Make",
    272: "Model",
    305: "Software",
    315: "Artist",
    33432: "Copyright",
    40092: "XPComment",
    40094: "XPKeywords",
    40095: "XPSubject",
}

_SD_PARAM_HINTS = ("steps:", "sampler:", "cfg scale:", "negative prompt:", "model hash:", "denoising strength:")
_XMP_BLOCK_RE = re.compile(rb"<x:xmpmeta\b.*?</x:xmpmeta>|<rdf:RDF\b.*?</rdf:RDF>", re.DOTALL | re.IGNORECASE)
_XMP_FIELD_RE = re.compile(
    r"(?:iptcExt:|xmp:|tiff:|dc:|pdf:|photoshop:|exif:|c2pa:)?("
    r"DigitalSourceType|CreatorTool|Software|credit|description|creator|prompt|parameters|generator"
    r")(?:\s*=\s*\"([^\"]{1,1000})\"|\s*>([^<]{1,1000})<)",
    re.IGNORECASE,
)
_C2PA_ASCII_MARKERS: tuple[bytes, ...] = (
    b"c2pa.assertions",
    b"c2pa.actions",
    b"c2pa.claim",
    b"c2pa.signature",
    b"urn:c2pa:",
)


def _truncate(text: str, limit: int = MAX_VALUE_PREVIEW) -> str:
    cleaned = " ".join(text.replace("\x00", " ").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."


def _decode_bytes(data: bytes) -> str:
    for enc in ("utf-8", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _decode_exif_value(tag_id: int, value: Any) -> str:
    if isinstance(value, str):
        return value.strip("\x00 ")
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        if tag_id in (40092, 40094, 40095):  # XP* alanları UTF-16LE
            return raw.decode("utf-16le", errors="ignore").strip("\x00 ")
        if tag_id == 37510:  # UserComment
            if raw.startswith(b"ASCII\x00\x00\x00"):
                return raw[8:].decode("ascii", errors="ignore").strip("\x00 ")
            if raw.startswith(b"UNICODE\x00"):
                return raw[8:].decode("utf-16", errors="ignore").strip("\x00 ")
        return _decode_bytes(raw).strip("\x00 ")
    if isinstance(value, tuple):
        if all(isinstance(v, int) and 0 <= v <= 255 for v in value):
            return _decode_exif_value(tag_id, bytes(value))
        return " ".join(str(v) for v in value)
    return str(value)


def _match_ai_generators(text: str) -> list[str]:
    return [name for name, pattern in AI_GENERATOR_PATTERNS if pattern.search(text)]


def _looks_like_sd_parameters(text: str) -> bool:
    low = text.lower()
    hits = sum(1 for hint in _SD_PARAM_HINTS if hint in low)
    return hits >= 2


def _looks_like_comfyui_json(text: str) -> tuple[bool, str]:
    stripped = text.strip()
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return False, ""
    try:
        parsed = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        return False, ""
    if not isinstance(parsed, dict):
        return False, ""
    if "nodes" in parsed and "links" in parsed and isinstance(parsed["nodes"], list):
        return True, "ComfyUI workflow JSON yapısı"
    for val in parsed.values():
        if isinstance(val, dict) and "class_type" in val and "inputs" in val:
            return True, "ComfyUI prompt düğüm grafiği"
    return False, ""


def _make_finding(konum: str, etiket: str, deger: str, neden: str, guven: float) -> dict[str, Any]:
    return {
        "konum": konum,
        "etiket": etiket,
        "deger": _truncate(deger),
        "neden": neden,
        "guven": guven,
    }


def _scan_exif(raw: bytes) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        with Image.open(io.BytesIO(raw)) as img:
            exif = img.getexif()
    except (UnidentifiedImageError, OSError, ValueError):
        return findings

    if not exif:
        return findings

    tag_values: list[tuple[str, str]] = []
    for tag_id, tag_name in _EXIF_TEXT_TAGS.items():
        if tag_id in exif:
            text = _decode_exif_value(tag_id, exif[tag_id])
            if text:
                tag_values.append((tag_name, text))

    try:
        exif_ifd = exif.get_ifd(0x8769)
        if exif_ifd and 37510 in exif_ifd:
            comment = _decode_exif_value(37510, exif_ifd[37510])
            if comment:
                tag_values.append(("UserComment", comment))
    except (KeyError, ValueError, OSError):
        pass

    for tag_name, text in tag_values:
        loc = f"EXIF {tag_name}"
        for gen in _match_ai_generators(text):
            findings.append(
                _make_finding(loc, gen, text, f"EXIF {tag_name} alanında bilinen AI üretici adı", 0.95)
            )
        if _looks_like_sd_parameters(text):
            findings.append(
                _make_finding(loc, "Stable Diffusion parameters", text, "EXIF içinde Stable Diffusion üretim parametreleri", 0.96)
            )
        for dst, dst_re in AI_DIGITAL_SOURCE_PATTERNS:
            if dst_re.search(text):
                findings.append(
                    _make_finding(loc, dst, text, "EXIF içinde IPTC/AI kaynak türü etiketi", 0.98)
                )

    return findings


def _scan_xmp(raw: bytes) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    blocks = _XMP_BLOCK_RE.findall(raw)
    if not blocks:
        return findings

    for block in blocks:
        text = _decode_bytes(block)
        # DigitalSourceType açık kontrolü
        for dst, dst_re in AI_DIGITAL_SOURCE_PATTERNS:
            if dst_re.search(text):
                findings.append(
                    _make_finding(
                        "XMP DigitalSourceType",
                        dst,
                        dst,
                        "XMP meta verisinde yapay zekâ üretim standardı (DigitalSourceType)",
                        0.98,
                    )
                )

        # XMP alanlarında bilinen üreticiler
        for match in _XMP_FIELD_RE.finditer(text):
            field_name = match.group(1)
            value = (match.group(2) or match.group(3) or "").strip()
            if not value:
                continue
            for gen in _match_ai_generators(value):
                findings.append(
                    _make_finding(
                        f"XMP {field_name}",
                        gen,
                        value,
                        f"XMP {field_name} alanında bilinen AI üretici adı",
                        0.95,
                    )
                )
            if _looks_like_sd_parameters(value):
                findings.append(
                    _make_finding(
                        f"XMP {field_name}",
                        "Stable Diffusion parameters",
                        value,
                        "XMP alanında Stable Diffusion üretim parametreleri",
                        0.96,
                    )
                )

    return findings


def _scan_c2pa(raw: bytes) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    has_uuid = C2PA_JUMBF_UUID in raw
    matched_markers = [m.decode("ascii") for m in _C2PA_ASCII_MARKERS if m in raw]
    has_jumb_c2pa = (b"jumb" in raw) and (b"c2pa" in raw)

    if not (has_uuid or matched_markers or has_jumb_c2pa):
        return findings

    marker_desc = ", ".join(matched_markers) if matched_markers else ("JUMBF C2PA UUID" if has_uuid else "jumb/c2pa")

    # C2PA bloğu içinde açık AI beyanı veya üretici adı var mı kontrol et
    idx = raw.find(b"c2pa")
    if idx == -1 and has_uuid:
        idx = raw.find(C2PA_JUMBF_UUID)
    window_start = max(0, idx - 256) if idx >= 0 else 0
    window_end = min(len(raw), (idx + 65536) if idx >= 0 else 65536)
    window_text = _decode_bytes(raw[window_start:window_end])

    ai_in_c2pa = any(dst_re.search(window_text) for _, dst_re in AI_DIGITAL_SOURCE_PATTERNS)
    gens_in_c2pa = _match_ai_generators(window_text)

    if ai_in_c2pa or gens_in_c2pa:
        extra = []
        if ai_in_c2pa:
            extra.append("trainedAlgorithmicMedia")
        extra.extend(gens_in_c2pa)
        findings.append(
            _make_finding(
                "C2PA (JUMBF)",
                f"C2PA AI imzası ({', '.join(dict.fromkeys(extra))})",
                marker_desc,
                "Dosyada yapay zekâ beyanı içeren C2PA Content Credentials imzası bulundu",
                0.98,
            )
        )
    else:
        findings.append(
            _make_finding(
                "C2PA (JUMBF)",
                "C2PA imzası",
                marker_desc,
                "Dosyada C2PA (Content Credentials / JUMBF) manifest imzası tespit edildi",
                0.78,
            )
        )

    return findings


def _safe_zlib_decompress(data: bytes) -> bytes | None:
    try:
        decomp = zlib.decompressobj()
        out = decomp.decompress(data, MAX_ZLIB_BYTES)
        return out
    except zlib.error:
        return None


def _parse_png_text_chunk(ctype: bytes, data: bytes) -> tuple[str, str] | None:
    if ctype == b"tEXt":
        sep = data.find(b"\x00")
        if sep <= 0:
            return None
        return _decode_bytes(data[:sep]), _decode_bytes(data[sep + 1 :])

    if ctype == b"zTXt":
        sep = data.find(b"\x00")
        if sep <= 0 or sep + 2 > len(data):
            return None
        if data[sep + 1] != 0:  # sadece deflate (0)
            return None
        decompressed = _safe_zlib_decompress(data[sep + 2 :])
        if decompressed is None:
            return None
        return _decode_bytes(data[:sep]), _decode_bytes(decompressed)

    if ctype == b"iTXt":
        sep1 = data.find(b"\x00")
        if sep1 <= 0 or sep1 + 3 > len(data):
            return None
        keyword = _decode_bytes(data[:sep1])
        comp_flag = data[sep1 + 1]
        comp_method = data[sep1 + 2]
        rest = data[sep1 + 3 :]
        sep_lang = rest.find(b"\x00")
        if sep_lang < 0:
            return None
        rest = rest[sep_lang + 1 :]
        sep_trans = rest.find(b"\x00")
        if sep_trans < 0:
            return None
        text_bytes = rest[sep_trans + 1 :]
        if comp_flag == 1:
            if comp_method != 0:
                return None
            decompressed = _safe_zlib_decompress(text_bytes)
            if decompressed is None:
                return None
            text_bytes = decompressed
        return keyword, _decode_bytes(text_bytes)

    return None


def _analyze_png_text_entry(chunk_type: str, keyword: str, value: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    key_low = keyword.strip().lower()
    loc = f"PNG {chunk_type} ({keyword})"

    # XMP chunk'ı ayrı olarak _scan_xmp tarafından da taranır; yine de boşsa çık
    if not value.strip():
        return findings

    if key_low == "parameters":
        reason = (
            "Stable Diffusion üretim parametreleri (Steps/Sampler/CFG)"
            if _looks_like_sd_parameters(value)
            else "PNG 'parameters' metin parçası (AI üretim bilgisi)"
        )
        findings.append(_make_finding(loc, "Stable Diffusion parameters", value, reason, 0.97))

    if key_low in ("prompt", "workflow"):
        is_comfy, comfy_reason = _looks_like_comfyui_json(value)
        if is_comfy:
            findings.append(_make_finding(loc, f"ComfyUI {key_low}", value, comfy_reason, 0.98))
        elif key_low == "prompt" and len(value.strip()) >= 8:
            findings.append(
                _make_finding(loc, "PNG prompt", value, "PNG içinde AI istem (prompt) metin parçası", 0.90)
            )

    if key_low in ("invokeai_metadata", "sd-metadata", "dream"):
        findings.append(
            _make_finding(loc, f"InvokeAI / SD ({keyword})", value, "Bilinen AI üretici PNG meta veri anahtarı", 0.96)
        )

    if key_low != "xml:com.adobe.xmp":
        for gen in _match_ai_generators(value):
            findings.append(
                _make_finding(loc, gen, value, f"PNG {chunk_type} '{keyword}' alanında bilinen AI üretici adı", 0.95)
            )
        if key_low != "parameters" and _looks_like_sd_parameters(value):
            findings.append(
                _make_finding(loc, "Stable Diffusion parameters", value, "PNG metin parçasında Stable Diffusion parametreleri", 0.95)
            )

    return findings


def _scan_png_chunks(raw: bytes) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not raw.startswith(PNG_SIGNATURE):
        return findings

    pos = len(PNG_SIGNATURE)
    total = len(raw)
    while pos + 12 <= total:
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        ctype = raw[pos + 4 : pos + 8]
        data_start = pos + 8
        data_end = data_start + length
        if data_end + 4 > total:
            break
        if ctype in (b"tEXt", b"zTXt", b"iTXt"):
            parsed = _parse_png_text_chunk(ctype, raw[data_start:data_end])
            if parsed is not None:
                keyword, value = parsed
                findings.extend(_analyze_png_text_entry(ctype.decode("ascii"), keyword, value))
        pos = data_end + 4
        if ctype == b"IEND":
            break

    return findings


def _scan_jpeg_comments(raw: bytes) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not raw.startswith(JPEG_SOI):
        return findings

    pos = 2
    total = len(raw)
    while pos + 4 <= total:
        if raw[pos] != 0xFF:
            break
        while pos < total and raw[pos] == 0xFF:
            pos += 1
        if pos >= total:
            break
        marker = raw[pos]
        pos += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            if marker == 0xD9:
                break
            continue
        if marker == 0xDA:  # Start of Scan - meta veri bitti
            break
        if pos + 2 > total:
            break
        seg_len = struct.unpack(">H", raw[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > total:
            break
        seg_data = raw[pos + 2 : pos + seg_len]
        pos += seg_len

        if marker == 0xFE:  # COM (Comment)
            text = _decode_bytes(seg_data).strip("\x00 ")
            if not text:
                continue
            for gen in _match_ai_generators(text):
                findings.append(
                    _make_finding("JPEG COM", gen, text, "JPEG yorum segmentinde bilinen AI üretici adı", 0.95)
                )
            if _looks_like_sd_parameters(text):
                findings.append(
                    _make_finding("JPEG COM", "Stable Diffusion parameters", text, "JPEG yorumunda Stable Diffusion parametreleri", 0.96)
                )
            is_comfy, comfy_reason = _looks_like_comfyui_json(text)
            if is_comfy:
                findings.append(_make_finding("JPEG COM", "ComfyUI JSON", text, comfy_reason, 0.97))

    return findings


def _deduplicate(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    unique: list[dict[str, Any]] = []
    for item in findings:
        key = (item["konum"].lower(), item["etiket"].lower())
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def analyze(image: LoadedImage) -> AnalysisResult:
    """Dosyanın ham baytlarında (image.raw) yapay zekâ üretim etiketlerini arar."""
    raw = image.raw or b""
    scanned_areas = ["EXIF", "XMP", "C2PA (JUMBF)", "PNG metin parçaları", "JPEG yorum (COM)"]

    if not raw:
        return AnalysisResult(
            title=TITLE,
            verdict="AI etiketi bulunamadı",
            level="ok",
            score=0.0,
            details={
                "ai_etiketi_bulundu": False,
                "bulgu_sayisi": 0,
                "bulgular": [],
                "taranan_alanlar": scanned_areas,
            },
        )

    all_findings: list[dict[str, Any]] = []
    all_findings.extend(_scan_exif(raw))
    all_findings.extend(_scan_xmp(raw))
    all_findings.extend(_scan_c2pa(raw))
    all_findings.extend(_scan_png_chunks(raw))
    all_findings.extend(_scan_jpeg_comments(raw))

    unique = _deduplicate(all_findings)

    if unique:
        max_conf = max(item["guven"] for item in unique)
        bonus = min(0.04, 0.01 * (len(unique) - 1))
        score = round(min(0.99, max_conf + bonus), 2)
        public_findings = [
            {
                "konum": item["konum"],
                "etiket": item["etiket"],
                "deger": item["deger"],
                "neden": item["neden"],
            }
            for item in unique
        ]
        verdict = f"AI etiketi bulundu ({len(unique)} bulgu)"
        found = True
    else:
        score = 0.0
        public_findings = []
        verdict = "AI etiketi bulunamadı"
        found = False

    return AnalysisResult(
        title=TITLE,
        verdict=verdict,
        score=score,
        level="warn" if found else "ok",
        details={
            "ai_etiketi_bulundu": found,
            "bulgu_sayisi": len(public_findings),
            "bulgular": public_findings,
            "taranan_alanlar": scanned_areas,
        },
        overlay=None,
    )
