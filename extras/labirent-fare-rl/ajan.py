"""Q-learning tabanlı pekiştirmeli öğrenme ajanı ve eğitim yardımcıları."""

from __future__ import annotations

from pathlib import Path
import numpy as np

from labirent import ODUL_ADIM, Labirent


class QAjan:
    """Tablo tabanlı (tabular) Q-learning ajanı."""

    def __init__(
        self,
        satir_sayisi: int,
        sutun_sayisi: int,
        alfa: float = 0.2,
        gama: float = 0.95,
        epsilon: float = 1.0,
        epsilon_azalma: float = 0.995,
        epsilon_min: float = 0.05,
        tohum: int | None = None,
    ) -> None:
        self.satir_sayisi = satir_sayisi
        self.sutun_sayisi = sutun_sayisi
        self.alfa = alfa                        # Öğrenme hızı (α)
        self.gama = gama                        # İndirim faktörü (γ)
        self.baslangic_epsilon = epsilon
        self.epsilon = epsilon                  # Keşif oranı (ε)
        self.epsilon_azalma = epsilon_azalma    # Her bölüm sonu ε çarpımı
        self.epsilon_min = epsilon_min          # ε alt sınırı
        self.tohum = tohum

        # Tekrar üretilebilir rastgelelik için NumPy üreteci
        self.rng = np.random.default_rng(tohum)

        # Q-tablosu: (satır, sütun, 4 eylem)
        # Keşifte duvarlar denenmez. Sıfır başlangıç değeri, uzun koridorların
        # negatif getirisinden yüksek kalır. Sürekli yürümenin getirisini kullan.
        self.baslangic_q = ODUL_ADIM / (1 - gama) if 0 <= gama < 1 else 0.0
        self.q_tablosu = np.full((satir_sayisi, sutun_sayisi, 4), self.baslangic_q)

    def eylem_sec(
        self, durum: tuple[int, int], kesif: bool = True, labirent: Labirent | None = None
    ) -> int:
        """Keşifte ve Q eşitliğinde önce yeni hücrelere yönelir.

        Yeni komşu kalmayınca geldiği yoldan ilk gezilmemiş yan yola kadar döner.
        """
        kesfediyor = kesif and self.rng.random() < self.epsilon
        if not kesfediyor:
            degerler = self.q_tablosu[durum]
            en_buyuk = np.max(degerler)
            en_iyiler = np.flatnonzero(np.isclose(degerler, en_buyuk, atol=1e-12, rtol=0.0))
            if len(en_iyiler) == 1 or labirent is None:
                return int(self.rng.choice(en_iyiler))

        if labirent is not None:
            yeni = labirent.gidilmemis_eylemler(durum)
            if yeni:
                return int(self.rng.choice(yeni))
            geri = labirent.geri_donus_eylemi(durum)
            if geri is not None:
                return geri
        return int(self.rng.integers(0, 4))

    def ogren(
        self,
        durum: tuple[int, int],
        eylem: int,
        odul: float,
        yeni_durum: tuple[int, int],
        bitti: bool,
    ) -> None:
        """Standart Q-learning güncellemesi yapar.

        Formül:
            Q(s,a) ← Q(s,a) + α [r + γ·max Q(s',·) − Q(s,a)]
        """
        r, c = durum
        yr, yc = yeni_durum
        mevcut_q = self.q_tablosu[r, c, eylem]

        if bitti:
            hedef = float(odul)
        else:
            hedef = float(odul) + self.gama * float(np.max(self.q_tablosu[yr, yc]))

        # Q(s,a) ← Q(s,a) + α [r + γ·max Q(s',·) − Q(s,a)]
        self.q_tablosu[r, c, eylem] = mevcut_q + self.alfa * (hedef - mevcut_q)

    def bolum_bitti(self) -> None:
        """Bölüm sonunda keşif oranını (epsilon) alt sınıra kadar azaltır."""
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_azalma)

    def sifirla(self) -> None:
        """Q-tablosunu, epsilon değerini ve rastgelelik üretecini sıfırlar."""
        self.q_tablosu.fill(self.baslangic_q)
        self.epsilon = self.baslangic_epsilon
        self.rng = np.random.default_rng(self.tohum)

    def kaydet(self, yol: str | Path) -> Path:
        """Q-tablosunu .npy dosyasına kaydeder."""
        dosya_yolu = Path(yol)
        if dosya_yolu.suffix.lower() != ".npy":
            dosya_yolu = Path(f"{dosya_yolu}.npy")
        np.save(dosya_yolu, self.q_tablosu)
        return dosya_yolu

    def yukle(self, yol: str | Path) -> None:
        """Q-tablosunu .npy dosyasından yükler."""
        dosya_yolu = Path(yol)
        if dosya_yolu.suffix.lower() != ".npy":
            dosya_yolu = Path(f"{dosya_yolu}.npy")
        if not dosya_yolu.exists():
            raise FileNotFoundError(f"Q-tablosu dosyası bulunamadı: {dosya_yolu}")

        yuklenen = np.load(dosya_yolu)
        if yuklenen.shape != self.q_tablosu.shape:
            raise ValueError(
                f"Q-tablosu boyutu uyumsuz: beklenen {self.q_tablosu.shape}, "
                f"dosyadaki {yuklenen.shape}"
            )
        self.q_tablosu = yuklenen.astype(np.float64, copy=True)


def egit(
    labirent: Labirent,
    ajan: QAjan,
    bolum_sayisi: int,
    *,
    tekrarlari_dondur: bool = False,
) -> tuple[list[int], list[float]] | tuple[list[int], list[float], list[int]]:
    """Ajanı belirtilen bölüm sayısı boyunca görselsiz ve hızlı biçimde eğitir.

    Her bölümün adım sayısını ve toplam ödülünü iki liste olarak döndürür.
    İstenirse üçüncü liste bölüm başına tekrar ziyaret sayılarını içerir.
    """
    adim_sayilari: list[int] = []
    toplam_oduller: list[float] = []
    tekrar_sayilari: list[int] = []

    for _ in range(bolum_sayisi):
        durum = labirent.reset()
        bitti = False
        bolum_odulu = 0.0

        while not bitti:
            eylem = ajan.eylem_sec(durum, kesif=True, labirent=labirent)
            yeni_durum, odul, bitti = labirent.adim(eylem)
            ajan.ogren(durum, eylem, odul, yeni_durum, bitti)
            durum = yeni_durum
            bolum_odulu += odul

        ajan.bolum_bitti()
        adim_sayilari.append(labirent.adim_sayisi)
        toplam_oduller.append(bolum_odulu)
        tekrar_sayilari.append(labirent.tekrar_sayisi)

    if tekrarlari_dondur:
        return adim_sayilari, toplam_oduller, tekrar_sayilari
    return adim_sayilari, toplam_oduller


def ogrenilen_yol(labirent: Labirent, ajan: QAjan) -> list[tuple[int, int]]:
    """Açgözlü (keşifsiz) politika ile F'den gidilen hücre listesini döndürür.

    Ajan döngüye girerse labirentin adım sınırında (maks_adim) durur.
    """
    durum = labirent.reset()
    yol: list[tuple[int, int]] = [durum]
    bitti = False

    while not bitti:
        eylem = ajan.eylem_sec(durum, kesif=False)
        yeni_durum, _odul, bitti = labirent.adim(eylem)
        yol.append(yeni_durum)
        durum = yeni_durum

    return yol
