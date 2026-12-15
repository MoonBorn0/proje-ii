"""Labirent ve Fare ortamı ile Q-learning ajanı için pytest testleri.

Bu test dosyası pygame'i içe aktarmaz; hem `extras/labirent-fare-rl` içinden
hem de repo kökünden (`pytest extras/labirent-fare-rl`) çalıştırılabilir.
"""

from __future__ import annotations

from pathlib import Path
import sys

KLASOR = Path(__file__).resolve().parent
if str(KLASOR) not in sys.path:
    sys.path.insert(0, str(KLASOR))

import numpy as np
import pytest

from ajan import QAjan, egit, ogrenilen_yol
from labirent import (
    EYLEM_ASAGI,
    EYLEM_SAG,
    EYLEM_SOL,
    EYLEM_YUKARI,
    ODUL_ADIM,
    ODUL_DUVAR,
    ODUL_KAPAN,
    ODUL_PEYNIR,
    ODUL_TEKRAR,
    Labirent,
)

KUCUK_LABIRENT = """\
#####
#F.P#
#K..#
#####"""


def test_duvara_carpma_yerinde_kalir_ve_eksi_bes_odul() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    baslangic = labirent.reset()
    assert baslangic == (1, 1)

    yeni_durum, odul, bitti = labirent.adim(EYLEM_YUKARI)
    assert yeni_durum == (1, 1)
    assert odul == ODUL_DUVAR == -5
    assert bitti is False

    yeni_durum_2, odul_2, bitti_2 = labirent.adim(EYLEM_SOL)
    assert yeni_durum_2 == (1, 1)
    assert odul_2 == -5
    assert bitti_2 is False
    assert labirent.tekrar_sayisi == 0


def test_tekrar_cezasi_yalnizca_ayni_bolumde_uygulanir() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    assert labirent.adim(EYLEM_SAG)[1] == ODUL_ADIM
    assert labirent.adim(EYLEM_SOL)[1] == ODUL_ADIM + ODUL_TEKRAR
    assert labirent.tekrar_sayisi == 1

    labirent.reset()
    assert labirent.tekrar_sayisi == 0
    assert labirent.ziyaret_edilen == {labirent.baslangic}
    assert labirent.adim(EYLEM_SAG)[1] == ODUL_ADIM


def test_gidilmemis_eylemler_duvar_kapan_ve_gezilenleri_dislar() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    assert labirent.gidilmemis_eylemler() == [EYLEM_SAG]
    labirent.adim(EYLEM_SAG)
    assert labirent.gidilmemis_eylemler(labirent.baslangic) == []
    assert set(labirent.gidilmemis_eylemler()) == {EYLEM_SAG, EYLEM_ASAGI}


def test_merak_kesifte_ve_esitlikte_yeni_hucreyi_secer() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=42)
    durum = labirent.baslangic
    for kesif in (True, False):
        assert ajan.eylem_sec(durum, kesif, labirent) == EYLEM_SAG

    labirent.adim(EYLEM_SAG)
    durum = labirent.fare_konum
    ajan.q_tablosu[durum][EYLEM_SOL] = 1
    assert ajan.eylem_sec(durum, kesif=False, labirent=labirent) == EYLEM_SOL


def test_peynire_ulasma_bitti_ve_arti_yuz_odul() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    labirent.reset()

    durum_1, odul_1, bitti_1 = labirent.adim(EYLEM_SAG)
    assert durum_1 == (1, 2)
    assert odul_1 == ODUL_ADIM == -1
    assert bitti_1 is False

    durum_2, odul_2, bitti_2 = labirent.adim(EYLEM_SAG)
    assert durum_2 == labirent.peynir
    assert odul_2 == ODUL_PEYNIR == 100
    assert bitti_2 is True


def test_kapana_girme_bitti_ve_eksi_yuz_odul() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    labirent.reset()

    durum, odul, bitti = labirent.adim(EYLEM_ASAGI)
    assert durum in labirent.kapanlar
    assert odul == ODUL_KAPAN == -100
    assert bitti is True


def test_adim_siniri_asilinca_bitti() -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    labirent.reset()

    for adim_no in range(1, labirent.maks_adim):
        _durum, _odul, bitti = labirent.adim(EYLEM_YUKARI)
        assert bitti is False, f"{adim_no}. adımda erken bitti."

    _durum, _odul, bitti = labirent.adim(EYLEM_YUKARI)
    assert bitti is True


@pytest.mark.parametrize("tohum", [1, 7, 42, 99, 2025])
def test_rastgele_labirent_yol_garantisi_ve_tekrar_uretilebilirlik(tohum: int) -> None:
    labirent_a = Labirent.rastgele(11, 11, tohum=tohum)
    labirent_b = Labirent.rastgele(11, 11, tohum=tohum)

    assert labirent_a.en_kisa_yol_uzunlugu() > 0
    assert labirent_a.metin_olarak() == labirent_b.metin_olarak()


def test_rastgele_labirent_kapanli_ve_cift_boyut_yol_garantisi() -> None:
    labirent = Labirent.rastgele(10, 10, tohum=123, kapan_sayisi=2)
    assert labirent.en_kisa_yol_uzunlugu() > 0


def test_hazir_labirent_2_kapanli_ve_cozulebilir() -> None:
    labirent = Labirent.hazir(2)
    assert len(labirent.kapanlar) >= 1
    assert labirent.en_kisa_yol_uzunlugu() > 0


@pytest.mark.parametrize("numara", [1, 2])
def test_merak_ilk_yuz_bolumde_ortalama_adimi_azaltir(numara: int) -> None:
    labirent = Labirent.hazir(numara)
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=42)
    meraksiz_adimlar = []
    for _ in range(100):
        durum = labirent.reset()
        while not labirent.bitti:
            eylem = ajan.eylem_sec(durum, kesif=True, labirent=None)
            yeni_durum, odul, bitti = labirent.adim(eylem)
            ajan.ogren(durum, eylem, odul, yeni_durum, bitti)
            durum = yeni_durum
        ajan.bolum_bitti()
        meraksiz_adimlar.append(labirent.adim_sayisi)

    ajan.sifirla()
    adimlar, _, tekrarlar = egit(labirent, ajan, 100, tekrarlari_dondur=True)
    assert len(tekrarlar) == 100
    assert tekrarlar[-1] == labirent.tekrar_sayisi
    assert np.mean(adimlar) <= 0.70 * np.mean(meraksiz_adimlar)


@pytest.mark.parametrize("labirent", [Labirent.hazir(2), Labirent.rastgele(tohum=42)])
def test_kapanli_ve_rastgele_labirentte_en_kisa_yol_ogrenilir(labirent: Labirent) -> None:
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=42)
    egit(labirent, ajan, 1000)
    yol = ogrenilen_yol(labirent, ajan)
    assert yol[-1] == labirent.peynir
    assert len(yol) - 1 == labirent.en_kisa_yol_uzunlugu()


def test_hazir_labirent_1_egitim_en_kisa_yolu_ogrenir_ve_adim_azalir() -> None:
    labirent = Labirent.hazir(1)
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=42)

    adimlar, _oduller = egit(labirent, ajan, bolum_sayisi=1000)

    # Öğrenilen açgözlü yol peynire ulaşmalı ve en kısa yola eşit olmalıdır
    yol = ogrenilen_yol(labirent, ajan)
    assert yol[0] == labirent.baslangic
    assert yol[-1] == labirent.peynir
    assert len(yol) - 1 == labirent.en_kisa_yol_uzunlugu()

    # Son 50 bölümün ortalama adım sayısı ilk 50 bölümden belirgin şekilde küçük olmalıdır
    ilk_50_ort = sum(adimlar[:50]) / 50
    son_50_ort = sum(adimlar[-50:]) / 50
    assert son_50_ort < ilk_50_ort * 0.5


def test_q_tablosu_kaydet_ve_yukle(tmp_path: Path) -> None:
    labirent = Labirent.hazir(1)
    ajan_1 = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=7)
    egit(labirent, ajan_1, bolum_sayisi=50)

    dosya = tmp_path / "test_q.npy"
    ajan_1.kaydet(dosya)

    ajan_2 = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=99)
    ajan_2.yukle(dosya)
    assert np.array_equal(ajan_1.q_tablosu, ajan_2.q_tablosu)


def test_pygame_import_edilmedi() -> None:
    assert "pygame" not in sys.modules
