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
    ODUL_PEYNIR,
    ODUL_TEKRAR,
    Labirent,
)

KUCUK_LABIRENT = """\
#####
#F.P#
##..#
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


def test_gidilmemis_eylemler_duvar_ve_gezilenleri_dislar() -> None:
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


@pytest.mark.parametrize("kesif", [True, False])
def test_cikmazdan_ilk_yan_yola_geri_doner(kesif: bool) -> None:
    labirent = Labirent("""
        ######
        #F...#
        ##P###
        ######
    """)
    ajan = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=42)
    assert labirent.geri_donus_eylemi() is None
    for _ in range(3):
        labirent.adim(EYLEM_SAG)

    assert labirent.yol_yigini == [(1, 1), (1, 2), (1, 3), (1, 4)]
    assert labirent.geri_donus_eylemi(labirent.baslangic) is None
    for sutun in (3, 2):
        assert labirent.gidilmemis_eylemler() == []
        assert labirent.geri_donus_eylemi() == EYLEM_SOL
        eylem = ajan.eylem_sec(labirent.fare_konum, kesif, labirent)
        assert eylem == EYLEM_SOL
        assert labirent.adim(eylem) == ((1, sutun), ODUL_ADIM + ODUL_TEKRAR, False)
        assert len(labirent.yol_yigini) == sutun
        assert labirent.yol_yigini[-1] == labirent.fare_konum

    assert ajan.eylem_sec(labirent.fare_konum, kesif, labirent) == EYLEM_ASAGI
    labirent.reset()
    assert labirent.yol_yigini == [labirent.baslangic]


def test_dongude_onceki_disinda_gezilmis_hucre_yigini_degistirmez() -> None:
    labirent = Labirent("F.P\n..#")
    for eylem in (EYLEM_SAG, EYLEM_ASAGI, EYLEM_SOL):
        labirent.adim(eylem)
    yol = labirent.yol_yigini.copy()
    labirent.adim(EYLEM_YUKARI)
    assert labirent.yol_yigini == yol
    assert labirent.geri_donus_eylemi() is None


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

    assert "K" not in labirent_a.metin_olarak()
    assert labirent_a.en_kisa_yol_uzunlugu() > 0
    assert labirent_a.metin_olarak() == labirent_b.metin_olarak()


def test_tohumsuz_labirentler_farklidir() -> None:
    ilk = Labirent.rastgele()
    assert ilk.ad == "Rastgele Labirent (15x11)"
    assert (ilk.sutun_sayisi, ilk.satir_sayisi) == (15, 11)
    assert ilk.izgara != Labirent.rastgele(tohum=None).izgara


@pytest.mark.parametrize("genislik,yukseklik", [(10, 11), (15, 10)])
def test_cift_boyut_reddedilir(genislik: int, yukseklik: int) -> None:
    with pytest.raises(ValueError, match="tek sayı"):
        Labirent.rastgele(genislik, yukseklik)


@pytest.mark.parametrize("tohum", [1, 7, 42, 99, 2025])
def test_tam_kesif_ilk_bolumde_peyniri_bulur(tohum: int) -> None:
    labirent = Labirent.rastgele(15, 11, tohum=tohum)
    ajan = QAjan(11, 15, epsilon=1.0, tohum=tohum)
    adimlar, _, tekrarlar = egit(labirent, ajan, 1, tekrarlari_dondur=True)
    assert labirent.fare_konum == labirent.peynir
    assert adimlar[0] <= 2 * labirent.metin_olarak().count(".")
    assert tekrarlar == [labirent.tekrar_sayisi]


@pytest.mark.parametrize("tohum", [42, 1, 7])
def test_rastgele_labirentte_en_kisa_yol_ogrenilir(tohum: int) -> None:
    labirent = Labirent.rastgele(15, 11, tohum=tohum)
    ajan = QAjan(11, 15, tohum=tohum)
    egit(labirent, ajan, 1000)
    yol = ogrenilen_yol(labirent, ajan)
    assert yol[0] == labirent.baslangic
    assert yol[-1] == labirent.peynir
    assert len(yol) - 1 == labirent.en_kisa_yol_uzunlugu()


def test_sifirla_q_tablosunu_baslangic_degerine_dondurur() -> None:
    ajan = QAjan(11, 15)
    ilk_tablo = ajan.q_tablosu.copy()
    ajan.ogren((1, 1), EYLEM_SAG, ODUL_PEYNIR, (1, 2), True)
    ajan.sifirla()
    assert np.array_equal(ajan.q_tablosu, ilk_tablo)


def test_q_tablosu_kaydet_ve_yukle(tmp_path: Path) -> None:
    labirent = Labirent(KUCUK_LABIRENT)
    ajan_1 = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=7)
    egit(labirent, ajan_1, bolum_sayisi=50)

    dosya = tmp_path / "test_q.npy"
    ajan_1.kaydet(dosya)

    ajan_2 = QAjan(labirent.satir_sayisi, labirent.sutun_sayisi, tohum=99)
    ajan_2.yukle(dosya)
    assert np.array_equal(ajan_1.q_tablosu, ajan_2.q_tablosu)


def test_pygame_import_edilmedi() -> None:
    assert "pygame" not in sys.modules
