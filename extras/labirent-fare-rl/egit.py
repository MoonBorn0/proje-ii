"""Labirent ve Fare — komut satırı Q-learning eğitim betiği.

Örnek kullanımlar:
    python egit.py --labirent 1 --bolum 1000 --tohum 42
    python egit.py --labirent 2 --bolum 1500 --tohum 42
    python egit.py --labirent rastgele --bolum 1000 --tohum 42
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

KLASOR = Path(__file__).resolve().parent
if str(KLASOR) not in sys.path:
    sys.path.insert(0, str(KLASOR))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ajan import QAjan, egit, ogrenilen_yol
from labirent import Labirent


def labirent_olustur(secim: str, tohum: int, genislik: int, yukseklik: int) -> Labirent:
    """Komut satırı argümanına göre hazır veya rastgele labirent döndürür."""
    secim_kucuk = secim.strip().lower()
    if secim_kucuk == "rastgele":
        return Labirent.rastgele(
            genislik=genislik,
            yukseklik=yukseklik,
            tohum=tohum,
            kapan_sayisi=2,
            ad=f"Rastgele Labirent ({genislik}x{yukseklik}, tohum={tohum})",
        )
    if secim_kucuk in ("1", "2"):
        return Labirent.hazir(int(secim_kucuk))
    raise ValueError(f"Desteklenmeyen labirent seçeneği: {secim!r}. '1', '2' veya 'rastgele' kullanın.")


def grafik_kaydet(
    adimlar: list[int],
    en_kisa_yol: int,
    labirent_adi: str,
    cikti_yolu: Path,
) -> None:
    """Bölüm-adım sayısını ve hareketli ortalamayı matplotlib ile PNG olarak kaydeder."""
    bolumler = np.arange(1, len(adimlar) + 1)
    adim_dizi = np.asarray(adimlar, dtype=np.float64)

    pencere = min(50, max(1, len(adimlar) // 10))
    kumulatif = np.cumsum(np.insert(adim_dizi, 0, 0.0))
    baslangic = np.maximum(0, np.arange(len(adimlar)) - pencere + 1)
    sayilar = np.arange(len(adimlar)) - baslangic + 1
    hareketli_ort = (kumulatif[1:] - kumulatif[baslangic]) / sayilar

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    ax.plot(bolumler, adim_dizi, color="#63b3ed", alpha=0.35, linewidth=1.0, label="Bölüm adım sayısı")
    ax.plot(
        bolumler,
        hareketli_ort,
        color="#dd6b20",
        linewidth=2.2,
        label=f"Hareketli ortalama (pencere={pencere})",
    )
    if en_kisa_yol > 0:
        ax.axhline(
            y=en_kisa_yol,
            color="#2f855a",
            linestyle="--",
            linewidth=1.6,
            label=f"En kısa yol (BFS = {en_kisa_yol} adım)",
        )

    ax.set_title(f"Q-Learning Öğrenme Eğrisi — {labirent_adi}", fontsize=13, fontweight="bold")
    ax.set_xlabel("Bölüm", fontsize=11)
    ax.set_ylabel("Adım Sayısı", fontsize=11)
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(cikti_yolu)
    plt.close(fig)


def argumanlari_coz(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Labirent ve Fare Q-learning ajanını komut satırından eğitir."
    )
    parser.add_argument(
        "--labirent",
        default="1",
        choices=("1", "2", "rastgele"),
        help="Kullanılacak labirent: '1', '2' veya 'rastgele' (varsayılan: 1).",
    )
    parser.add_argument(
        "--bolum",
        type=int,
        default=1000,
        help="Toplam eğitim bölümü sayısı (varsayılan: 1000).",
    )
    parser.add_argument(
        "--tohum",
        type=int,
        default=42,
        help="Tekrar üretilebilirlik için rastgelelik tohumu (varsayılan: 42).",
    )
    parser.add_argument(
        "--genislik",
        type=int,
        default=11,
        help="Rastgele labirent genişliği (varsayılan: 11).",
    )
    parser.add_argument(
        "--yukseklik",
        type=int,
        default=11,
        help="Rastgele labirent yüksekliği (varsayılan: 11).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = argumanlari_coz(argv)
    if args.bolum <= 0:
        raise ValueError("--bolum pozitif bir tam sayı olmalıdır.")

    labirent = labirent_olustur(args.labirent, args.tohum, args.genislik, args.yukseklik)
    en_kisa = labirent.en_kisa_yol_uzunlugu()
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=args.tohum)

    print(f"Labirent: {labirent.ad}")
    print(
        f"Boyut: {labirent.satir_sayisi}x{labirent.sutun_sayisi} | "
        f"En kısa yol (BFS): {en_kisa} adım | Toplam bölüm: {args.bolum} | Tohum: {args.tohum}"
    )
    print("-" * 72)

    tum_adimlar: list[int] = []
    tum_oduller: list[float] = []
    rapor_araligi = 100
    kalan = args.bolum
    tamamlanan = 0

    while kalan > 0:
        parca = min(rapor_araligi, kalan)
        adimlar, oduller, tekrarlar = egit(labirent, ajan, parca, tekrarlari_dondur=True)
        tum_adimlar.extend(adimlar)
        tum_oduller.extend(oduller)
        tamamlanan += parca
        kalan -= parca

        ort_adim = float(np.mean(adimlar))
        ort_odul = float(np.mean(oduller))
        print(
            f"Bölüm {tamamlanan:4d}/{args.bolum} | "
            f"Son {parca:3d} bölüm ort. adım: {ort_adim:6.2f} | "
            f"Ort. ödül: {ort_odul:7.2f} | ort. tekrar ziyaret: {np.mean(tekrarlar):6.2f} | "
            f"ε = {ajan.epsilon:.3f}"
        )

    print("-" * 72)

    yol = ogrenilen_yol(labirent, ajan)
    ogrenilen_adim = len(yol) - 1
    peynire_ulasti = yol[-1] == labirent.peynir

    if peynire_ulasti:
        fark = ogrenilen_adim - en_kisa
        if fark == 0:
            durum_metni = "Optimum (en kısa yol ile birebir eşit!)"
        else:
            durum_metni = f"En kısa yoldan +{fark} adım uzun"
        print(f"Öğrenilen yol peynire ulaştı: {ogrenilen_adim} adım | En kısa yol: {en_kisa} adım ({durum_metni})")
    else:
        print(
            f"Öğrenilen yol peynire ulaşamadı (son konum: {yol[-1]}, adım: {ogrenilen_adim}, "
            f"en kısa yol: {en_kisa} adım)."
        )

    q_dosya = ajan.kaydet(KLASOR / "q_tablosu.npy")
    grafik_dosya = KLASOR / "ogrenme_egrisi.png"
    grafik_kaydet(tum_adimlar, en_kisa, labirent.ad, grafik_dosya)

    print(f"Q-tablosu kaydedildi: {q_dosya}")
    print(f"Öğrenme eğrisi kaydedildi: {grafik_dosya}")


if __name__ == "__main__":
    main()
