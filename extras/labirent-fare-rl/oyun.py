"""Labirent ve Fare — Q-learning 2D görsel arayüz (pygame).

Çalıştırma:
    python oyun.py
"""

from __future__ import annotations

from pathlib import Path
import sys

KLASOR = Path(__file__).resolve().parent
if str(KLASOR) not in sys.path:
    sys.path.insert(0, str(KLASOR))

import numpy as np
import pygame

from ajan import QAjan, egit, ogrenilen_yol
from labirent import (
    DUVAR,
    EYLEM_ASAGI,
    EYLEM_SAG,
    EYLEM_SOL,
    EYLEM_YONLERI,
    EYLEM_YUKARI,
    PEYNIR,
    Labirent,
)

# Pencere ve zamanlama sabitleri
PENCERE_GENISLIK = 1040
PENCERE_YUKSEKLIK = 720
FPS = 60
HIZ_KADEMELERI = (2, 5, 10, 20, 40, 80, 160, 320)
VARSAYILAN_HIZ_INDEKSI = 2  # 10 adım/sn
Q_DOSYA_YOLU = KLASOR / "q_tablosu.npy"

# Renk paleti (koyu arduvaz tema)
RENK_ARKAPLAN = (18, 22, 30)
RENK_PANEL = (28, 34, 46)
RENK_PANEL_KENAR = (55, 65, 85)
RENK_ZEMIN = (36, 43, 58)
RENK_IZGARA = (48, 56, 74)
RENK_DUVAR = (72, 82, 102)
RENK_DUVAR_UST = (96, 108, 132)
RENK_METIN = (232, 237, 245)
RENK_METIN_SOLUK = (155, 166, 186)
RENK_YESIL = (56, 193, 114)
RENK_TURUNCU = (246, 173, 85)
RENK_MAVI = (99, 179, 237)
RENK_KIRMIZI = (235, 87, 87)
RENK_ALTIN = (250, 204, 21)

# Yerleşim dikdörtgenleri
LABIRENT_ALAN = pygame.Rect(20, 20, 610, 595)
BILGI_ALAN = pygame.Rect(650, 20, 370, 325)
GRAFIK_ALAN = pygame.Rect(650, 360, 370, 255)
KONTROL_ALAN = pygame.Rect(20, 630, 1000, 74)
ANA_MENU_DUGME = pygame.Rect(BILGI_ALAN.right - 16 - 92, BILGI_ALAN.y + 10, 92, 26)

# Sonuç kutusu yerleşimi ve düğmeleri (labirent alanının ortasında)
SONUC_KUTU = pygame.Rect(
    LABIRENT_ALAN.centerx - 230,
    LABIRENT_ALAN.centery - 103,
    460,
    206,
)
SONUC_DUGMELERI: tuple[tuple[str, tuple[int, int, int]], ...] = (
    ("Baştan Başla", RENK_YESIL),
    ("Ana Menü", RENK_MAVI),
)
SONUC_DUGME_DIKDORTGENLER: tuple[pygame.Rect, ...] = (
    pygame.Rect(SONUC_KUTU.x + 24, SONUC_KUTU.y + 116, 198, 50),
    pygame.Rect(SONUC_KUTU.x + 238, SONUC_KUTU.y + 116, 198, 50),
)

# Ana menü yerleşimi ve seçenekleri
MENU_PANEL = pygame.Rect(170, 80, 700, 560)
MENU_DEKOR_ALAN = pygame.Rect(310, 112, 420, 84)
MENU_DUGMELERI: tuple[tuple[str, tuple[int, int, int]], ...] = (
    ("Fare Öğrensin (Q-Learning)", RENK_YESIL),
    ("Kendin Oyna (Yön Tuşları)", RENK_TURUNCU),
    ("Çıkış", RENK_KIRMIZI),
)
MENU_DUGME_DIKDORTGENLER: tuple[pygame.Rect, ...] = tuple(
    pygame.Rect(300, 344 + i * 74, 440, 58) for i in range(len(MENU_DUGMELERI))
)


def yazi_tipi_olustur(boyut: int, kalin: bool = False) -> pygame.font.Font:
    """Türkçe karakterleri destekleyen sistem yazı tipini oluşturur."""
    return pygame.font.SysFont("segoeui,arial,dejavusans", boyut, bold=kalin)


def renk_karistir(
    renk_a: tuple[int, int, int],
    renk_b: tuple[int, int, int],
    oran: float,
) -> tuple[int, int, int]:
    """İki RGB rengini 0..1 arasındaki oranla doğrusal olarak karıştırır."""
    t = max(0.0, min(1.0, oran))
    return (
        int(renk_a[0] + (renk_b[0] - renk_a[0]) * t),
        int(renk_a[1] + (renk_b[1] - renk_a[1]) * t),
        int(renk_a[2] + (renk_b[2] - renk_a[2]) * t),
    )


class LabirentOyunu:
    """Labirent ve Fare görsel arayüz kontrolcüsü."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Labirent ve Fare — Q-Learning (Pekiştirmeli Öğrenme)")
        self.ekran = pygame.display.set_mode((PENCERE_GENISLIK, PENCERE_YUKSEKLIK))
        self.saat = pygame.time.Clock()

        # Yazı tipleri
        self.font_baslik = yazi_tipi_olustur(20, kalin=True)
        self.font_alt_baslik = yazi_tipi_olustur(15, kalin=True)
        self.font_normal = yazi_tipi_olustur(14, kalin=False)
        self.font_kucuk = yazi_tipi_olustur(12, kalin=False)
        self.font_kucuk_kalin = yazi_tipi_olustur(13, kalin=True)
        self.font_bildirim = yazi_tipi_olustur(18, kalin=True)
        self.font_sonuc_baslik = yazi_tipi_olustur(28, kalin=True)
        self.font_sonuc_dugme = yazi_tipi_olustur(17, kalin=True)
        self.font_menu_baslik = yazi_tipi_olustur(40, kalin=True)
        self.font_menu_alt = yazi_tipi_olustur(18, kalin=False)
        self.font_menu_dugme = yazi_tipi_olustur(20, kalin=True)

        # Mod ve durum değişkenleri
        self.calisiyor = True
        self.mod = "menu"  # "menu" | "egitim" | "gosterim" | "elle"
        self.duraklatildi = False
        self.sonuc_bekleniyor = False
        self.sonuc_baslik = ""
        self.sonuc_alt_metin = ""
        self.sonuc_secili_dugme = 0
        self.isi_haritasi_acik = False
        self.hiz_indeksi = VARSAYILAN_HIZ_INDEKSI
        self.adim_biriktirici = 0.0
        self.fare_yonu = EYLEM_SAG

        # Ana menü ve elle oyun durumu
        self.menu_secili_dugme = 0
        self.elle_bitti = False
        self.elle_sonuc_metni = ""
        self.elle_sonuc_renk = RENK_YESIL
        self.elle_en_iyi_skorlar: dict[tuple[str, ...], int] = {}
        self._labirent_anahtari: tuple[str, ...] = ()

        # Bildirim çubuğu
        self.bildirim_metni = ""
        self.bildirim_sure = 0.0
        self.bildirim_renk = RENK_MAVI

        # Ortam ve ajan
        self.labirent: Labirent
        self.ajan: QAjan
        self.en_kisa_yol = -1

        # İstatistik geçmişi
        self.bolum_no = 0
        self.son_bolum_adimi: int | None = None
        self.bu_bolum_odulu = 0.0
        self.son_bolum_odulu: float | None = None
        self.bolum_adimlari: list[int] = []
        self.bu_bolum_yolu: list[tuple[int, int]] = []
        self.son_bolum_yolu: list[tuple[int, int]] = []

        self._labirenti_yukle(Labirent.rastgele(genislik=15, yukseklik=11), hedef_mod="menu")

    @property
    def adim_hizi(self) -> int:
        return HIZ_KADEMELERI[self.hiz_indeksi]

    @property
    def elle_en_iyi_skor(self) -> int | None:
        return self.elle_en_iyi_skorlar.get(self._labirent_anahtari)

    def bildirim_goster(
        self,
        metin: str,
        sure: float = 1.4,
        renk: tuple[int, int, int] = RENK_MAVI,
    ) -> None:
        """Labirent üzerinde kısa süreli bilgi bildirimi gösterir."""
        self.bildirim_metni = metin
        self.bildirim_sure = sure
        self.bildirim_renk = renk

    def _menuden_baslat(self, secim_indeksi: int) -> None:
        """Ana menüdeki düğme seçimine göre yeni rastgele labirentle ilgili modu başlatır veya çıkar."""
        if secim_indeksi == 0:
            yeni_labirent = Labirent.rastgele(genislik=15, yukseklik=11)
            self._labirenti_yukle(yeni_labirent, hedef_mod="egitim")
            self.bildirim_goster(f"Eğitim başladı: {self.labirent.ad}", sure=1.5, renk=RENK_YESIL)
        elif secim_indeksi == 1:
            yeni_labirent = Labirent.rastgele(genislik=15, yukseklik=11)
            self._labirenti_yukle(yeni_labirent, hedef_mod="elle")
            self.bildirim_goster(
                "Kendin Oyna: Ok tuşları veya WASD",
                sure=1.8,
                renk=RENK_TURUNCU,
            )
        elif secim_indeksi == 2:
            self.calisiyor = False

    def _sonucu_ac(self, baslik: str, alt_metin: str) -> None:
        """Peynir bulunduğunda labirent ortasındaki sonuç kutusunu açar."""
        self.sonuc_bekleniyor = True
        self.sonuc_baslik = baslik
        self.sonuc_alt_metin = alt_metin
        self.sonuc_secili_dugme = 0
        self.adim_biriktirici = 0.0
        self.bildirim_sure = 0.0
        self.bildirim_metni = ""

    def _sonucu_kapat(self) -> None:
        """Sonuç bekleme ekranını kapatır."""
        self.sonuc_bekleniyor = False
        self.sonuc_baslik = ""
        self.sonuc_alt_metin = ""
        self.sonuc_secili_dugme = 0

    def _sonuc_bastan_basla(self) -> None:
        """Sonuç ekranından 'Baştan Başla' seçildiğinde mevcut modu yeniden başlatır."""
        self._sonucu_kapat()
        if self.mod == "elle":
            self._elle_yeniden_baslat()
        elif self.mod == "gosterim":
            self.duraklatildi = False
            self.adim_biriktirici = 0.0
            self._yeni_bolum_baslat()
            self.bildirim_goster("Öğrenilmiş yol yeniden gösteriliyor...", sure=1.2, renk=RENK_ALTIN)
        else:
            # Eğitim modu: Q-tablosu ve öğrenilenler korunur, yeni deneme başlar
            self.duraklatildi = False
            self.adim_biriktirici = 0.0
            self._yeni_bolum_baslat()

    def _sonuc_dugmesi_uygula(self, secim_indeksi: int) -> None:
        """Sonuç kutusundaki düğme seçimini uygular."""
        if secim_indeksi == 0:
            self._sonuc_bastan_basla()
        elif secim_indeksi == 1:
            self._ana_menuye_don()

    def _ana_menuye_don(self) -> None:
        """Oyun modundan ana menüye döner."""
        self._sonucu_kapat()
        self.mod = "menu"
        self.duraklatildi = False
        self.elle_bitti = False
        self.elle_sonuc_metni = ""
        self.bildirim_sure = 0.0
        self.bildirim_metni = ""

    def _elle_yeniden_baslat(self, bildirim: str = "Baştan başlandı.") -> None:
        """Kendin Oyna modunda fareyi başlangıca döndürür."""
        self._sonucu_kapat()
        self.elle_bitti = False
        self.elle_sonuc_metni = ""
        self._yeni_bolum_baslat()
        if bildirim:
            self.bildirim_goster(bildirim, sure=1.0, renk=RENK_TURUNCU)

    def _labirenti_yukle(self, yeni_labirent: Labirent, hedef_mod: str | None = None) -> None:
        """Yeni labirent kurar ve ajanı/istatistikleri sıfırlar."""
        self.labirent = yeni_labirent
        self._labirent_anahtari = tuple("".join(satir) for satir in self.labirent.izgara)
        self.en_kisa_yol = self.labirent.en_kisa_yol_uzunlugu()
        self.ajan = QAjan(self.labirent.satir_sayisi, self.labirent.sutun_sayisi)
        if hedef_mod is None:
            hedef_mod = "elle" if self.mod == "elle" else "egitim"
        self._gecmisi_sifirla(hedef_mod=hedef_mod)

    def _gecmisi_sifirla(self, hedef_mod: str = "egitim") -> None:
        """Eğitim sayaçlarını ve mevcut bölümü sıfırlar."""
        self._sonucu_kapat()
        self.bolum_no = 0
        self.son_bolum_adimi = None
        self.son_bolum_odulu = None
        self.bolum_adimlari.clear()
        self.son_bolum_yolu.clear()
        self.mod = hedef_mod
        self.duraklatildi = False
        self.elle_bitti = False
        self.elle_sonuc_metni = ""
        self.adim_biriktirici = 0.0
        self._yeni_bolum_baslat()

    def _yeni_bolum_baslat(self) -> None:
        """Labirenti yeni bölüm için başlangıç konumuna getirir."""
        baslangic = self.labirent.reset()
        self.bu_bolum_odulu = 0.0
        self.bu_bolum_yolu = [baslangic]
        self.fare_yonu = EYLEM_SAG

    def _egitim_adimi(self) -> None:
        """Eğitim modunda tek bir Q-learning adımı yürütür."""
        durum = self.labirent.fare_konum
        eylem = self.ajan.eylem_sec(durum, kesif=True, labirent=self.labirent)
        self.fare_yonu = eylem
        yeni_durum, odul, bitti = self.labirent.adim(eylem)
        self.ajan.ogren(durum, eylem, odul, yeni_durum, bitti)
        self.bu_bolum_odulu += odul
        self.bu_bolum_yolu.append(yeni_durum)

        if bitti:
            peynir_bulundu = yeni_durum == self.labirent.peynir
            self.ajan.bolum_bitti()
            self.bolum_no += 1
            adim = self.labirent.adim_sayisi
            self.son_bolum_adimi = adim
            self.son_bolum_odulu = self.bu_bolum_odulu
            self.bolum_adimlari.append(adim)
            self.son_bolum_yolu = list(self.bu_bolum_yolu)
            if peynir_bulundu:
                if self.en_kisa_yol > 0:
                    alt_metin = (
                        f"Deneme {self.bolum_no}: {adim} adımda buldu "
                        f"(en kısa yol: {self.en_kisa_yol})"
                    )
                else:
                    alt_metin = f"Deneme {self.bolum_no}: {adim} adımda buldu"
                self._sonucu_ac("Peynir bulundu!", alt_metin)
            else:
                self._yeni_bolum_baslat()

    def _gosterim_adimi(self) -> None:
        """G modunda keşifsiz (açgözlü) tek bir adım yürütür."""
        durum = self.labirent.fare_konum
        eylem = self.ajan.eylem_sec(durum, kesif=False)
        self.fare_yonu = eylem
        yeni_durum, odul, bitti = self.labirent.adim(eylem)
        self.bu_bolum_odulu += odul
        self.bu_bolum_yolu.append(yeni_durum)

        if bitti:
            self.son_bolum_yolu = list(self.bu_bolum_yolu)
            self.duraklatildi = True
            if yeni_durum == self.labirent.peynir:
                adim = self.labirent.adim_sayisi
                if self.en_kisa_yol > 0:
                    alt_metin = f"Öğrenilmiş yol: {adim} adım (en kısa yol: {self.en_kisa_yol})"
                else:
                    alt_metin = f"Öğrenilmiş yol: {adim} adım"
                self._sonucu_ac("Peynir bulundu!", alt_metin)
            else:
                self.bildirim_goster(
                    "Adım sınırına ulaşıldı (öğrenme yetersiz).",
                    sure=2.0,
                    renk=RENK_TURUNCU,
                )

    def _elle_adim(self, eylem: int) -> None:
        """Elle oyun modunda kullanıcının yön tuşları/WASD ile verdiği eylemi uygular."""
        if self.elle_bitti:
            return

        self.fare_yonu = eylem
        yeni_durum, odul, bitti = self.labirent.adim(eylem)
        self.bu_bolum_odulu += odul
        self.bu_bolum_yolu.append(yeni_durum)

        if bitti:
            self.son_bolum_yolu = list(self.bu_bolum_yolu)
            self.elle_bitti = True
            adim = self.labirent.adim_sayisi
            if yeni_durum == self.labirent.peynir:
                onceki_en_iyi = self.elle_en_iyi_skor
                if onceki_en_iyi is None or adim < onceki_en_iyi:
                    self.elle_en_iyi_skorlar[self._labirent_anahtari] = adim

                if self.en_kisa_yol > 0:
                    mesaj = f"{adim} adımda buldun! En kısa yol: {self.en_kisa_yol}"
                else:
                    mesaj = f"Peyniri {adim} adımda buldun!"
                self.elle_sonuc_metni = mesaj
                self.elle_sonuc_renk = RENK_YESIL
                self._sonucu_ac("Peynir bulundu!", mesaj)
            else:
                self.elle_sonuc_metni = "Adım sınırı doldu!"
                self.elle_sonuc_renk = RENK_TURUNCU
                self.bildirim_goster("Adım sınırı doldu!", sure=2.5, renk=RENK_TURUNCU)

    def _hizli_egit_500(self) -> None:
        """500 bölümü görselsiz hızlı eğitir ve grafiği/izi günceller."""
        self._sonucu_kapat()
        adimlar, oduller = egit(self.labirent, self.ajan, 500)
        self.bolum_no += len(adimlar)
        self.bolum_adimlari.extend(adimlar)
        self.son_bolum_adimi = adimlar[-1]
        self.son_bolum_odulu = oduller[-1]
        self.son_bolum_yolu = ogrenilen_yol(self.labirent, self.ajan)
        self.mod = "egitim"
        self.duraklatildi = False
        self.elle_bitti = False
        self.elle_sonuc_metni = ""
        self.adim_biriktirici = 0.0
        self._yeni_bolum_baslat()
        self.bildirim_goster("500 bölüm hızlı eğitildi!", sure=1.6, renk=RENK_YESIL)

    def _menu_olayi_isle(self, olay: pygame.event.Event) -> None:
        """Ana menü ekranındaki fare ve klavye olaylarını işler."""
        if olay.type == pygame.MOUSEMOTION:
            for i, dikdortgen in enumerate(MENU_DUGME_DIKDORTGENLER):
                if dikdortgen.collidepoint(olay.pos):
                    self.menu_secili_dugme = i
                    break
            return

        if olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
            for i, dikdortgen in enumerate(MENU_DUGME_DIKDORTGENLER):
                if dikdortgen.collidepoint(olay.pos):
                    self.menu_secili_dugme = i
                    self._menuden_baslat(i)
                    return
            return

        if olay.type != pygame.KEYDOWN:
            return

        tus = olay.key
        if tus == pygame.K_ESCAPE:
            self.calisiyor = False
        elif tus in (pygame.K_UP, pygame.K_w):
            self.menu_secili_dugme = (self.menu_secili_dugme - 1) % len(MENU_DUGMELERI)
        elif tus in (pygame.K_DOWN, pygame.K_s):
            self.menu_secili_dugme = (self.menu_secili_dugme + 1) % len(MENU_DUGMELERI)
        elif tus in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._menuden_baslat(self.menu_secili_dugme)

    def _olaylari_isle(self) -> None:
        """Klavye, fare ve pencere olaylarını işler."""
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                self.calisiyor = False
                return

            if self.mod == "menu":
                self._menu_olayi_isle(olay)
                if not self.calisiyor or self.mod != "menu":
                    return
                continue

            if olay.type == pygame.MOUSEMOTION:
                if self.sonuc_bekleniyor:
                    for i, dikdortgen in enumerate(SONUC_DUGME_DIKDORTGENLER):
                        if dikdortgen.collidepoint(olay.pos):
                            self.sonuc_secili_dugme = i
                            break
                continue

            if olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                if ANA_MENU_DUGME.collidepoint(olay.pos):
                    self._ana_menuye_don()
                    return
                if self.sonuc_bekleniyor:
                    for i, dikdortgen in enumerate(SONUC_DUGME_DIKDORTGENLER):
                        if dikdortgen.collidepoint(olay.pos):
                            self.sonuc_secili_dugme = i
                            self._sonuc_dugmesi_uygula(i)
                            return
                continue

            if olay.type != pygame.KEYDOWN:
                continue

            tus = olay.key
            karakter = olay.unicode

            if tus == pygame.K_ESCAPE:
                self._ana_menuye_don()
                return

            # Sonuç bekleme ekranı klavye kontrolleri (Sol/Sağ + Enter, Boşluk: Baştan Başla)
            if self.sonuc_bekleniyor:
                if tus in (pygame.K_LEFT, pygame.K_a):
                    self.sonuc_secili_dugme = (self.sonuc_secili_dugme - 1) % len(SONUC_DUGMELERI)
                    continue
                if tus in (pygame.K_RIGHT, pygame.K_d):
                    self.sonuc_secili_dugme = (self.sonuc_secili_dugme + 1) % len(SONUC_DUGMELERI)
                    continue
                if tus in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._sonuc_dugmesi_uygula(self.sonuc_secili_dugme)
                    if self.mod == "menu":
                        return
                    continue
                if tus == pygame.K_SPACE:
                    self._sonuc_bastan_basla()
                    continue

            # Elle oyun modunda yön tuşları, WASD ve yeniden başlatma (R / Enter)
            if self.mod == "elle":
                if tus in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.elle_bitti:
                    self._elle_yeniden_baslat()
                    continue
                if tus == pygame.K_r:
                    self._elle_yeniden_baslat()
                    continue
                yon_haritasi = {
                    pygame.K_UP: EYLEM_YUKARI,
                    pygame.K_w: EYLEM_YUKARI,
                    pygame.K_RIGHT: EYLEM_SAG,
                    pygame.K_d: EYLEM_SAG,
                    pygame.K_DOWN: EYLEM_ASAGI,
                    pygame.K_s: EYLEM_ASAGI,
                    pygame.K_LEFT: EYLEM_SOL,
                    pygame.K_a: EYLEM_SOL,
                }
                if tus in yon_haritasi:
                    self._elle_adim(yon_haritasi[tus])
                    continue

            # Boşluk: eğitimi duraklat / sürdür
            if tus == pygame.K_SPACE:
                if self.mod != "egitim":
                    self.mod = "egitim"
                    self.duraklatildi = False
                    self.elle_bitti = False
                    self.elle_sonuc_metni = ""
                    self._yeni_bolum_baslat()
                    self.bildirim_goster("Eğitim moduna dönüldü.", sure=1.2)
                else:
                    self.duraklatildi = not self.duraklatildi
                    durum_metni = "Eğitim duraklatıldı." if self.duraklatildi else "Eğitim sürüyor."
                    self.bildirim_goster(durum_metni, sure=1.0)
                continue

            # + / - : animasyon hızı
            if tus in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS) or karakter == "+":
                if self.hiz_indeksi < len(HIZ_KADEMELERI) - 1:
                    self.hiz_indeksi += 1
                self.bildirim_goster(f"Hız: {self.adim_hizi} adım/sn", sure=0.9)
                continue

            if tus in (pygame.K_MINUS, pygame.K_KP_MINUS) or karakter == "-":
                if self.hiz_indeksi > 0:
                    self.hiz_indeksi -= 1
                self.bildirim_goster(f"Hız: {self.adim_hizi} adım/sn", sure=0.9)
                continue

            # E: 500 bölümü görselsiz hızlı eğit
            if tus == pygame.K_e:
                self._hizli_egit_500()
                continue

            # G: öğrenilmiş yolu göster (keşifsiz adım adım animasyon)
            if tus == pygame.K_g:
                self._sonucu_kapat()
                self.mod = "gosterim"
                self.duraklatildi = False
                self.elle_bitti = False
                self.elle_sonuc_metni = ""
                self.adim_biriktirici = 0.0
                self._yeni_bolum_baslat()
                self.bildirim_goster("Öğrenilmiş yol gösteriliyor (keşifsiz)...", sure=1.4, renk=RENK_ALTIN)
                continue

            # M: elle oyna / tekrar M ile eğitime dön
            if tus == pygame.K_m:
                self._sonucu_kapat()
                if self.mod == "elle":
                    self.mod = "egitim"
                    self.duraklatildi = False
                    self.elle_bitti = False
                    self.elle_sonuc_metni = ""
                    self._yeni_bolum_baslat()
                    self.bildirim_goster("Eğitim moduna dönüldü.", sure=1.2)
                else:
                    self.mod = "elle"
                    self.duraklatildi = False
                    self.elle_bitti = False
                    self.elle_sonuc_metni = ""
                    self._yeni_bolum_baslat()
                    self.bildirim_goster("Elle oyun modu (Ok tuşları / WASD)", sure=1.5, renk=RENK_TURUNCU)
                continue

            # H: Q değerleri ısı haritası ve en iyi eylem okları
            if tus == pygame.K_h:
                self.isi_haritasi_acik = not self.isi_haritasi_acik
                metin = "Isı haritası açıldı." if self.isi_haritasi_acik else "Isı haritası kapatıldı."
                self.bildirim_goster(metin, sure=1.0)
                continue

            # N: yeni rastgele labirent
            if tus == pygame.K_n:
                yeni = Labirent.rastgele(genislik=15, yukseklik=11)
                self._labirenti_yukle(yeni)
                self.bildirim_goster("Yeni rastgele labirent üretildi.", sure=1.3)
                continue

            # S / L: Q-tablosunu kaydet / yükle (elle modda S aşağı yönüdür)
            if tus == pygame.K_s and self.mod != "elle":
                kayit_yolu = self.ajan.kaydet(Q_DOSYA_YOLU)
                self.bildirim_goster(f"Kaydedildi: {kayit_yolu.name}", sure=1.5, renk=RENK_YESIL)
                continue

            if tus == pygame.K_l:
                try:
                    self.ajan.yukle(Q_DOSYA_YOLU)
                    self._sonucu_kapat()
                    self.son_bolum_yolu = ogrenilen_yol(self.labirent, self.ajan)
                    self.elle_bitti = False
                    self.elle_sonuc_metni = ""
                    self._yeni_bolum_baslat()
                    self.bildirim_goster(
                        f"Yüklendi: {Q_DOSYA_YOLU.name}",
                        sure=1.5,
                        renk=RENK_YESIL,
                    )
                except (FileNotFoundError, ValueError) as hata:
                    self.bildirim_goster(str(hata), sure=2.2, renk=RENK_KIRMIZI)
                continue

            # R: ajanı sıfırla
            if tus == pygame.K_r:
                self.ajan.sifirla()
                self._gecmisi_sifirla()
                self.bildirim_goster("Ajan ve Q-tablosu sıfırlandı.", sure=1.3, renk=RENK_TURUNCU)
                continue

    def _guncelle(self, dt: float) -> None:
        """Zaman tabanlı animasyon ve öğrenme adımlarını ilerletir."""
        if self.bildirim_sure > 0.0:
            self.bildirim_sure = max(0.0, self.bildirim_sure - dt)

        if self.mod in ("menu", "elle") or self.duraklatildi or self.sonuc_bekleniyor:
            return

        # Gösterim modunda yolun izlenebilmesi için hızı makul üst sınırda tut
        etkin_hiz = min(self.adim_hizi, 12) if self.mod == "gosterim" else self.adim_hizi
        self.adim_biriktirici += dt * etkin_hiz

        # Tek karede çok fazla adım birikmesini engelle
        en_fazla_adim = max(1, etkin_hiz // 10)
        islenen = 0
        while self.adim_biriktirici >= 1.0 and islenen < en_fazla_adim:
            self.adim_biriktirici -= 1.0
            islenen += 1
            if self.mod == "egitim":
                self._egitim_adimi()
                if self.sonuc_bekleniyor:
                    self.adim_biriktirici = 0.0
                    break
            elif self.mod == "gosterim":
                self._gosterim_adimi()
                if self.duraklatildi or self.sonuc_bekleniyor:
                    self.adim_biriktirici = 0.0
                    break

    def _hucre_geometrisi(self) -> tuple[int, int, int]:
        """Labirent hücre boyutunu ve merkezlenmiş başlangıç (x, y) koordinatını döner."""
        ic_genislik = LABIRENT_ALAN.width - 24
        ic_yukseklik = LABIRENT_ALAN.height - 24
        hucre_boy = min(
            ic_genislik // self.labirent.sutun_sayisi,
            ic_yukseklik // self.labirent.satir_sayisi,
        )
        toplam_w = hucre_boy * self.labirent.sutun_sayisi
        toplam_h = hucre_boy * self.labirent.satir_sayisi
        bas_x = LABIRENT_ALAN.x + (LABIRENT_ALAN.width - toplam_w) // 2
        bas_y = LABIRENT_ALAN.y + (LABIRENT_ALAN.height - toplam_h) // 2
        return hucre_boy, bas_x, bas_y

    def _labirenti_ciz(self) -> None:
        """Labirent, ısı haritası, fare izi, peynir ve fareyi çizer."""
        pygame.draw.rect(self.ekran, RENK_PANEL, LABIRENT_ALAN, border_radius=10)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, LABIRENT_ALAN, width=1, border_radius=10)

        hucre_boy, bas_x, bas_y = self._hucre_geometrisi()

        # Isı haritası için en büyük / en küçük Q değerlerini hesapla
        en_yuksek_q = 1.0
        en_dusuk_q = -1.0
        if self.isi_haritasi_acik:
            gecilebilir_max_q: list[float] = []
            for r in range(self.labirent.satir_sayisi):
                for c in range(self.labirent.sutun_sayisi):
                    if self.labirent.izgara[r][c] != DUVAR:
                        gecilebilir_max_q.append(float(np.max(self.ajan.q_tablosu[r, c])))
            if gecilebilir_max_q:
                en_yuksek_q = max(1.0, max(gecilebilir_max_q))
                en_dusuk_q = min(-1.0, min(gecilebilir_max_q))

        # 1. Hücreleri ve ısı haritasını çiz
        for r in range(self.labirent.satir_sayisi):
            for c in range(self.labirent.sutun_sayisi):
                x = bas_x + c * hucre_boy
                y = bas_y + r * hucre_boy
                dikdortgen = pygame.Rect(x, y, hucre_boy, hucre_boy)
                hucre = self.labirent.izgara[r][c]

                if hucre == DUVAR:
                    pygame.draw.rect(self.ekran, RENK_DUVAR, dikdortgen.inflate(-2, -2), border_radius=5)
                    ust_serit = pygame.Rect(x + 3, y + 3, max(2, hucre_boy - 6), max(2, hucre_boy // 6))
                    pygame.draw.rect(self.ekran, RENK_DUVAR_UST, ust_serit, border_radius=3)
                    continue

                zemin_rengi = RENK_ZEMIN
                q_degerleri = self.ajan.q_tablosu[r, c]
                if self.isi_haritasi_acik and np.any(np.abs(q_degerleri) > 1e-9):
                    max_q = float(np.max(q_degerleri))
                    if max_q >= 0.0:
                        oran = max_q / en_yuksek_q
                        zemin_rengi = renk_karistir(RENK_ZEMIN, (36, 150, 92), oran)
                    else:
                        oran = abs(max_q) / abs(en_dusuk_q)
                        zemin_rengi = renk_karistir(RENK_ZEMIN, (165, 58, 58), oran)

                pygame.draw.rect(self.ekran, zemin_rengi, dikdortgen)
                pygame.draw.rect(self.ekran, RENK_IZGARA, dikdortgen, width=1)

                # Isı haritası açıksa en iyi eylem okunu çiz
                if (
                    self.isi_haritasi_acik
                    and hucre != PEYNIR
                    and np.any(np.abs(q_degerleri) > 1e-9)
                ):
                    en_iyi_eylem = int(np.argmax(q_degerleri))
                    self._ok_ciz(x + hucre_boy // 2, y + hucre_boy // 2, hucre_boy, en_iyi_eylem)

        # Eğitimde bu bölümün keşfi: şu anki yol sarımsı, girip geri dönülen çıkmazlar kırmızımsı
        if self.mod == "egitim" and not self.isi_haritasi_acik:
            yol = set(self.labirent.yol_yigini)
            for r, c in self.labirent.ziyaret_edilen:
                ton = (150, 130, 60) if (r, c) in yol else (150, 70, 70)
                hucre = pygame.Rect(bas_x + c * hucre_boy, bas_y + r * hucre_boy, hucre_boy, hucre_boy)
                pygame.draw.rect(self.ekran, renk_karistir(RENK_ZEMIN, ton, 0.45), hucre.inflate(-2, -2))

        # 2. Son bölümün fare izini soluk renkle çiz
        self._yol_izi_ciz(self.son_bolum_yolu, hucre_boy, bas_x, bas_y, (90, 160, 215), kalinlik=3)

        # Gösterim veya elle oyun modunda güncel izi belirgin çiz
        if self.mod in ("gosterim", "elle"):
            iz_rengi = RENK_ALTIN if self.mod == "gosterim" else RENK_TURUNCU
            self._yol_izi_ciz(self.bu_bolum_yolu, hucre_boy, bas_x, bas_y, iz_rengi, kalinlik=4)

        # 3. Peyniri çiz
        for r in range(self.labirent.satir_sayisi):
            for c in range(self.labirent.sutun_sayisi):
                if self.labirent.izgara[r][c] == PEYNIR:
                    merkez_x = bas_x + c * hucre_boy + hucre_boy // 2
                    merkez_y = bas_y + r * hucre_boy + hucre_boy // 2
                    self._peynir_ciz(merkez_x, merkez_y, hucre_boy)

        # 4. Fareyi çiz
        fr, fc = self.labirent.fare_konum
        fare_x = bas_x + fc * hucre_boy + hucre_boy // 2
        fare_y = bas_y + fr * hucre_boy + hucre_boy // 2
        self._fare_ciz(fare_x, fare_y, hucre_boy)

        # 5. Sonuç kutusu, elle oyun sonuç bandı veya kısa bildirim (varsa)
        if self.sonuc_bekleniyor:
            self._sonuc_kutusu_ciz()
            if self.bildirim_sure > 0.0 and self.bildirim_metni:
                self._bildirim_ciz()
        elif self.mod == "elle" and self.elle_bitti and self.elle_sonuc_metni:
            self._elle_sonuc_bandi_ciz()
        elif self.bildirim_sure > 0.0 and self.bildirim_metni:
            self._bildirim_ciz()

    def _ok_ciz(self, cx: int, cy: int, hucre_boy: int, eylem: int) -> None:
        """Hücre merkezine en iyi eylem yönünü gösteren küçük bir ok çizer."""
        dr, dc = EYLEM_YONLERI[eylem]
        uzunluk = max(6, int(hucre_boy * 0.28))
        bas = (cx - dc * uzunluk // 2, cy - dr * uzunluk // 2)
        uc = (cx + dc * uzunluk // 2, cy + dr * uzunluk // 2)
        renk = (235, 242, 250)
        pygame.draw.line(self.ekran, renk, bas, uc, 2)

        # Ok başı üçgeni
        bas_boy = max(4, int(hucre_boy * 0.13))
        perp_x, perp_y = -dr, dc
        p1 = (uc[0] + dc * 2, uc[1] + dr * 2)
        p2 = (uc[0] - dc * bas_boy + perp_x * (bas_boy // 2 + 1), uc[1] - dr * bas_boy + perp_y * (bas_boy // 2 + 1))
        p3 = (uc[0] - dc * bas_boy - perp_x * (bas_boy // 2 + 1), uc[1] - dr * bas_boy - perp_y * (bas_boy // 2 + 1))
        pygame.draw.polygon(self.ekran, renk, [p1, p2, p3])

    def _yol_izi_ciz(
        self,
        yol: list[tuple[int, int]],
        hucre_boy: int,
        bas_x: int,
        bas_y: int,
        renk: tuple[int, int, int],
        kalinlik: int = 3,
    ) -> None:
        """Hücre listesini soluk yol çizgisi ve noktalarla çizer."""
        if len(yol) < 2:
            return
        noktalar = [
            (bas_x + c * hucre_boy + hucre_boy // 2, bas_y + r * hucre_boy + hucre_boy // 2)
            for r, c in yol
        ]
        # Yumuşak görünüm için arka planla karıştırılmış soluk ton
        soluk = renk_karistir(RENK_ZEMIN, renk, 0.55)
        pygame.draw.lines(self.ekran, soluk, False, noktalar, kalinlik)
        nokta_ycap = max(2, hucre_boy // 14)
        for nokta in noktalar[1:-1]:
            pygame.draw.circle(self.ekran, soluk, nokta, nokta_ycap)

    def _peynir_ciz(self, cx: int, cy: int, hucre_boy: int) -> None:
        """Üçgen dilimli ve delikli sevimli peynir çizimi."""
        r = max(8, int(hucre_boy * 0.34))
        noktalar = [
            (cx - r, cy + int(r * 0.7)),
            (cx + r, cy + int(r * 0.7)),
            (cx - int(r * 0.25), cy - int(r * 0.85)),
        ]
        pygame.draw.polygon(self.ekran, (252, 211, 77), noktalar)
        pygame.draw.polygon(self.ekran, (217, 149, 25), noktalar, width=2)

        # Peynir delikleri
        delik_r = max(2, r // 5)
        pygame.draw.circle(self.ekran, (205, 138, 22), (cx - r // 4, cy + r // 4), delik_r)
        pygame.draw.circle(self.ekran, (205, 138, 22), (cx + r // 3, cy + r // 3), max(1, delik_r - 1))
        pygame.draw.circle(self.ekran, (205, 138, 22), (cx - r // 6, cy - r // 5), max(1, delik_r - 1))

    def _fare_ciz(self, cx: int, cy: int, hucre_boy: int) -> None:
        """Yuvarlak kulaklı, pembe burunlu, bıyıklı sevimli fare çizimi."""
        govde_r = max(8, int(hucre_boy * 0.30))
        dr, dc = EYLEM_YONLERI[self.fare_yonu]

        # Kuyruk (hareket yönünün tersine doğru)
        kuyruk_bas = (cx - dc * govde_r, cy - dr * govde_r)
        kuyruk_orta = (
            cx - dc * int(govde_r * 1.45) + dr * (govde_r // 3),
            cy - dr * int(govde_r * 1.45) - dc * (govde_r // 3),
        )
        kuyruk_uc = (
            cx - dc * int(govde_r * 1.7) - dr * (govde_r // 4),
            cy - dr * int(govde_r * 1.7) + dc * (govde_r // 4),
        )
        pygame.draw.lines(self.ekran, (230, 150, 168), False, [kuyruk_bas, kuyruk_orta, kuyruk_uc], 2)

        # Kulaklar
        kulak_r = max(4, int(govde_r * 0.50))
        sol_kulak = (cx - int(govde_r * 0.68), cy - int(govde_r * 0.68))
        sag_kulak = (cx + int(govde_r * 0.68), cy - int(govde_r * 0.68))
        for kx, ky in (sol_kulak, sag_kulak):
            pygame.draw.circle(self.ekran, (175, 182, 196), (kx, ky), kulak_r)
            pygame.draw.circle(self.ekran, (118, 126, 142), (kx, ky), kulak_r, width=1)
            pygame.draw.circle(self.ekran, (244, 164, 182), (kx, ky), max(2, kulak_r // 2))

        # Gövde
        pygame.draw.circle(self.ekran, (206, 212, 224), (cx, cy), govde_r)
        pygame.draw.circle(self.ekran, (124, 132, 148), (cx, cy), govde_r, width=2)

        # Gözler (yöne hafif kaydırılmış)
        bakis_x = dc * max(1, govde_r // 5)
        bakis_y = dr * max(1, govde_r // 5)
        goz_r = max(2, govde_r // 5)
        for isaret in (-1, 1):
            gx = cx + isaret * max(3, govde_r // 3) + bakis_x
            gy = cy - max(2, govde_r // 5) + bakis_y
            pygame.draw.circle(self.ekran, (24, 28, 36), (gx, gy), goz_r)
            pygame.draw.circle(self.ekran, (255, 255, 255), (gx - 1, gy - 1), max(1, goz_r // 2))

        # Pembe burun ve ince bıyıklar
        burun_x = cx + dc * max(2, govde_r // 3)
        burun_y = cy + max(2, govde_r // 4) + dr * max(1, govde_r // 5)
        pygame.draw.circle(self.ekran, (244, 114, 142), (burun_x, burun_y), max(2, govde_r // 4))

        biyik_u = max(4, govde_r // 2)
        pygame.draw.line(self.ekran, (110, 118, 134), (burun_x - 3, burun_y), (burun_x - 3 - biyik_u, burun_y - 2), 1)
        pygame.draw.line(self.ekran, (110, 118, 134), (burun_x - 3, burun_y + 1), (burun_x - 3 - biyik_u, burun_y + 3), 1)
        pygame.draw.line(self.ekran, (110, 118, 134), (burun_x + 3, burun_y), (burun_x + 3 + biyik_u, burun_y - 2), 1)
        pygame.draw.line(self.ekran, (110, 118, 134), (burun_x + 3, burun_y + 1), (burun_x + 3 + biyik_u, burun_y + 3), 1)

    def _bildirim_ciz(self) -> None:
        """Labirentin üst kısmında kısa süreli bildirim kutusu çizer."""
        yazi = self.font_bildirim.render(self.bildirim_metni, True, (255, 255, 255))
        kutu_w = yazi.get_width() + 34
        kutu_h = yazi.get_height() + 14
        kutu = pygame.Rect(
            LABIRENT_ALAN.centerx - kutu_w // 2,
            LABIRENT_ALAN.y + 16,
            kutu_w,
            kutu_h,
        )
        pygame.draw.rect(self.ekran, self.bildirim_renk, kutu, border_radius=8)
        pygame.draw.rect(self.ekran, (255, 255, 255), kutu, width=1, border_radius=8)
        self.ekran.blit(yazi, (kutu.x + 17, kutu.y + 7))

    def _elle_sonuc_bandi_ciz(self) -> None:
        """Kendin Oyna modunda bölüm bitince sonuç ve yeniden başlama bandını çizer."""
        ana_yazi = self.font_bildirim.render(self.elle_sonuc_metni, True, (255, 255, 255))
        alt_yazi = self.font_kucuk.render(
            "Yeniden başlamak için R veya Enter'a bas",
            True,
            (238, 243, 250),
        )
        kutu_w = max(ana_yazi.get_width(), alt_yazi.get_width()) + 40
        kutu_h = ana_yazi.get_height() + alt_yazi.get_height() + 20
        kutu = pygame.Rect(
            LABIRENT_ALAN.centerx - kutu_w // 2,
            LABIRENT_ALAN.y + 16,
            kutu_w,
            kutu_h,
        )
        kutu_renk = renk_karistir(RENK_ARKAPLAN, self.elle_sonuc_renk, 0.85)
        pygame.draw.rect(self.ekran, kutu_renk, kutu, border_radius=8)
        pygame.draw.rect(self.ekran, (255, 255, 255), kutu, width=1, border_radius=8)
        self.ekran.blit(ana_yazi, (kutu.centerx - ana_yazi.get_width() // 2, kutu.y + 8))
        self.ekran.blit(
            alt_yazi,
            (kutu.centerx - alt_yazi.get_width() // 2, kutu.y + 12 + ana_yazi.get_height()),
        )

    def _dugme_ciz(
        self,
        dikdortgen: pygame.Rect,
        etiket: str,
        vurgu: tuple[int, int, int],
        yazi_tipi: pygame.font.Font,
        *,
        secili: bool = False,
        uzerinde: bool = False,
        kose_yaricapi: int = 10,
        sol_serit: bool = True,
        secim_oku: bool = True,
    ) -> None:
        """Menü ve sonuç ekranı düğmelerini ortak görsel stille çizer."""
        if uzerinde:
            dolgu = renk_karistir(RENK_ZEMIN, vurgu, 0.38)
            kenar = vurgu
            kenar_kalinlik = 2
            yazi_renk = (255, 255, 255)
        elif secili:
            dolgu = renk_karistir(RENK_ZEMIN, vurgu, 0.24)
            kenar = vurgu
            kenar_kalinlik = 2
            yazi_renk = RENK_METIN
        else:
            dolgu = renk_karistir(RENK_ZEMIN, vurgu, 0.08)
            kenar = RENK_PANEL_KENAR
            kenar_kalinlik = 1
            yazi_renk = RENK_METIN

        pygame.draw.rect(self.ekran, dolgu, dikdortgen, border_radius=kose_yaricapi)
        pygame.draw.rect(self.ekran, kenar, dikdortgen, width=kenar_kalinlik, border_radius=kose_yaricapi)

        if sol_serit:
            serit = pygame.Rect(dikdortgen.x + 8, dikdortgen.y + 10, 5, dikdortgen.height - 20)
            pygame.draw.rect(self.ekran, vurgu, serit, border_radius=3)

        if secim_oku and (secili or uzerinde):
            ok_x = dikdortgen.x + 22
            ok_y = dikdortgen.centery
            pygame.draw.polygon(
                self.ekran,
                vurgu,
                [(ok_x, ok_y - 6), (ok_x + 9, ok_y), (ok_x, ok_y + 6)],
            )

        yazi = yazi_tipi.render(etiket, True, yazi_renk)
        self.ekran.blit(
            yazi,
            (
                dikdortgen.centerx - yazi.get_width() // 2,
                dikdortgen.centery - yazi.get_height() // 2,
            ),
        )

    def _sonuc_kutusu_ciz(self) -> None:
        """Labirent alanının ortasında yarı saydam 'Peynir bulundu!' sonuç kutusunu çizer."""
        kutu = SONUC_KUTU
        yuzey = pygame.Surface((kutu.width, kutu.height), pygame.SRCALPHA)
        pygame.draw.rect(
            yuzey,
            (*RENK_PANEL, 224),
            yuzey.get_rect(),
            border_radius=14,
        )
        pygame.draw.rect(
            yuzey,
            (*RENK_YESIL, 245),
            yuzey.get_rect(),
            width=2,
            border_radius=14,
        )
        self.ekran.blit(yuzey, kutu.topleft)

        # Başlık ve alt bilgi metni
        baslik = self.font_sonuc_baslik.render(self.sonuc_baslik, True, RENK_YESIL)
        self.ekran.blit(baslik, (kutu.centerx - baslik.get_width() // 2, kutu.y + 20))

        alt_yazi = self.font_alt_baslik.render(self.sonuc_alt_metin, True, RENK_METIN)
        if alt_yazi.get_width() > kutu.width - 32:
            alt_yazi = self.font_normal.render(self.sonuc_alt_metin, True, RENK_METIN)
        self.ekran.blit(alt_yazi, (kutu.centerx - alt_yazi.get_width() // 2, kutu.y + 66))

        pygame.draw.line(
            self.ekran,
            RENK_PANEL_KENAR,
            (kutu.x + 28, kutu.y + 100),
            (kutu.right - 28, kutu.y + 100),
            1,
        )

        # "Baştan Başla" ve "Ana Menü" düğmeleri
        fare_pos = pygame.mouse.get_pos()
        for i, ((etiket, vurgu), dikdortgen) in enumerate(zip(SONUC_DUGMELERI, SONUC_DUGME_DIKDORTGENLER)):
            self._dugme_ciz(
                dikdortgen,
                etiket,
                vurgu,
                self.font_sonuc_dugme,
                secili=(i == self.sonuc_secili_dugme),
                uzerinde=dikdortgen.collidepoint(fare_pos),
                kose_yaricapi=9,
                sol_serit=True,
                secim_oku=True,
            )

        ipucu = self.font_kucuk.render(
            "Sol/Sağ: Seç   |   Enter: Onayla   |   Boşluk: Baştan Başla",
            True,
            RENK_METIN_SOLUK,
        )
        self.ekran.blit(ipucu, (kutu.centerx - ipucu.get_width() // 2, kutu.y + 178))

    def _menu_ciz(self) -> None:
        """Açılış ekranını (ana menüyü) çizer."""
        # Arka plan hafif ızgara dokusu
        izgara_renk = renk_karistir(RENK_ARKAPLAN, RENK_IZGARA, 0.35)
        for gx in range(0, PENCERE_GENISLIK, 40):
            pygame.draw.line(self.ekran, izgara_renk, (gx, 0), (gx, PENCERE_YUKSEKLIK), 1)
        for gy in range(0, PENCERE_YUKSEKLIK, 40):
            pygame.draw.line(self.ekran, izgara_renk, (0, gy), (PENCERE_GENISLIK, gy), 1)

        # Ana menü kartı
        pygame.draw.rect(self.ekran, RENK_PANEL, MENU_PANEL, border_radius=14)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, MENU_PANEL, width=1, border_radius=14)

        # Üst dekor: fare, iz noktaları ve peynir
        pygame.draw.rect(self.ekran, RENK_ZEMIN, MENU_DEKOR_ALAN, border_radius=10)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, MENU_DEKOR_ALAN, width=1, border_radius=10)

        dekor_y = MENU_DEKOR_ALAN.centery
        for i in range(7):
            nx = 425 + i * 30
            nokta_renk = renk_karistir(RENK_MAVI, RENK_ALTIN, i / 6)
            pygame.draw.circle(self.ekran, nokta_renk, (nx, dekor_y), 3)

        eski_yon = self.fare_yonu
        self.fare_yonu = EYLEM_SAG
        self._fare_ciz(365, dekor_y, 84)
        self.fare_yonu = eski_yon
        self._peynir_ciz(675, dekor_y, 84)

        # Başlık ve alt başlık
        baslik = self.font_menu_baslik.render("LABİRENT VE FARE", True, RENK_METIN)
        baslik_y = 216
        self.ekran.blit(baslik, (MENU_PANEL.centerx - baslik.get_width() // 2, baslik_y))

        alt_baslik = self.font_menu_alt.render(
            "Pekiştirmeli öğrenme ile peyniri bul",
            True,
            RENK_METIN_SOLUK,
        )
        alt_y = baslik_y + baslik.get_height() + 4
        self.ekran.blit(alt_baslik, (MENU_PANEL.centerx - alt_baslik.get_width() // 2, alt_y))

        pygame.draw.line(
            self.ekran,
            RENK_PANEL_KENAR,
            (MENU_PANEL.x + 60, 318),
            (MENU_PANEL.right - 60, 318),
            1,
        )

        fare_pos = pygame.mouse.get_pos()

        # Ana menü büyük düğmeleri
        for i, ((etiket, vurgu), dikdortgen) in enumerate(zip(MENU_DUGMELERI, MENU_DUGME_DIKDORTGENLER)):
            self._dugme_ciz(
                dikdortgen,
                etiket,
                vurgu,
                self.font_menu_dugme,
                secili=(i == self.menu_secili_dugme),
                uzerinde=dikdortgen.collidepoint(fare_pos),
            )

        # Alt klavye ipucu satırı
        ipucu = self.font_kucuk.render(
            "Yukarı/Aşağı: Düğme Seç   |   Enter: Başlat   |   Esc: Çıkış",
            True,
            RENK_METIN_SOLUK,
        )
        self.ekran.blit(ipucu, (MENU_PANEL.centerx - ipucu.get_width() // 2, 592))

    def _bilgi_paneli_ciz(self) -> None:
        """Sağ üstteki istatistik ve durum bilgi panelini çizer."""
        pygame.draw.rect(self.ekran, RENK_PANEL, BILGI_ALAN, border_radius=10)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, BILGI_ALAN, width=1, border_radius=10)

        # Panel başlığı ve sağa yaslı sabit "Ana Menü" düğmesi
        baslik = self.font_baslik.render("Labirent ve Fare", True, RENK_METIN)
        maks_baslik_w = ANA_MENU_DUGME.x - (BILGI_ALAN.x + 16) - 10
        if baslik.get_width() > maks_baslik_w:
            baslik = self.font_alt_baslik.render("Labirent ve Fare", True, RENK_METIN)
        self.ekran.blit(
            baslik,
            (BILGI_ALAN.x + 16, ANA_MENU_DUGME.centery - baslik.get_height() // 2),
        )

        fare_pos = pygame.mouse.get_pos()
        self._dugme_ciz(
            ANA_MENU_DUGME,
            "Ana Menü",
            RENK_MAVI,
            self.font_kucuk_kalin,
            secili=False,
            uzerinde=ANA_MENU_DUGME.collidepoint(fare_pos),
            kose_yaricapi=6,
            sol_serit=False,
            secim_oku=False,
        )

        # Mod etiketi
        if self.mod == "elle":
            if self.sonuc_bekleniyor:
                mod_metin, mod_renk = "Mod: Kendin Oyna (Peynir Bulundu)", RENK_YESIL
            else:
                mod_metin, mod_renk = "Mod: Kendin Oyna (Yön / WASD)", RENK_TURUNCU
        elif self.mod == "gosterim":
            if self.sonuc_bekleniyor:
                mod_metin, mod_renk = "Mod: Öğrenilmiş Yol (Peynir Bulundu)", RENK_YESIL
            elif self.duraklatildi:
                mod_metin, mod_renk = "Mod: Öğrenilmiş Yol (Bitti)", RENK_ALTIN
            else:
                mod_metin, mod_renk = "Mod: Öğrenilmiş Yol", RENK_ALTIN
        elif self.sonuc_bekleniyor:
            mod_metin, mod_renk = "Mod: Eğitim (Peynir Bulundu)", RENK_YESIL
        elif self.duraklatildi:
            mod_metin, mod_renk = "Mod: Eğitim (Duraklatıldı)", RENK_TURUNCU
        else:
            mod_metin, mod_renk = "Mod: Eğitim (Çalışıyor)", RENK_YESIL

        etiket_kutu = pygame.Rect(BILGI_ALAN.x + 16, BILGI_ALAN.y + 44, BILGI_ALAN.width - 32, 26)
        pygame.draw.rect(self.ekran, renk_karistir(RENK_PANEL, mod_renk, 0.22), etiket_kutu, border_radius=6)
        pygame.draw.rect(self.ekran, mod_renk, etiket_kutu, width=1, border_radius=6)
        mod_yazi = self.font_alt_baslik.render(mod_metin, True, mod_renk)
        self.ekran.blit(mod_yazi, (etiket_kutu.x + 10, etiket_kutu.y + 4))

        en_kisa_str = f"{self.en_kisa_yol} adım" if self.en_kisa_yol > 0 else "Yok"

        if self.mod == "elle":
            en_iyi = self.elle_en_iyi_skor
            if en_iyi is None:
                en_iyi_str = "—"
            elif self.en_kisa_yol > 0 and en_iyi == self.en_kisa_yol:
                en_iyi_str = f"{en_iyi} adım (En kısa!)"
            else:
                en_iyi_str = f"{en_iyi} adım"

            if self.sonuc_bekleniyor:
                durum_str = "Peynir bulundu!"
            elif self.elle_bitti:
                durum_str = "Tamamlandı (R / Enter)"
            else:
                durum_str = "Oynanıyor"
            satirlar = [
                ("Labirent:", self.labirent.ad),
                ("Durum:", durum_str),
                ("Adım sayısı:", f"{self.labirent.adim_sayisi} / {self.labirent.maks_adim}"),
                ("En kısa yol:", en_kisa_str),
                ("En iyi skorun:", en_iyi_str),
                ("Toplam ödül:", f"{self.bu_bolum_odulu:+.0f}"),
                ("Kontrol:", "Ok tuşları / WASD"),
                ("Yeniden başla:", "R veya Enter"),
                ("Ana menü:", "Esc"),
            ]
        else:
            son_adim_str = f"{self.son_bolum_adimi} adım" if self.son_bolum_adimi is not None else "—"
            son_odul_str = f"{self.son_bolum_odulu:+.0f}" if self.son_bolum_odulu is not None else "—"
            satirlar = [
                ("Labirent:", self.labirent.ad),
                ("Bölüm no:", str(self.bolum_no)),
                ("Bu bölüm adımı:", f"{self.labirent.adim_sayisi} / {self.labirent.maks_adim}"),
                ("Son bölüm adımı:", son_adim_str),
                ("En kısa yol (BFS):", en_kisa_str),
                ("Epsilon (ε):", f"{self.ajan.epsilon:.3f}"),
                ("Toplam ödül:", f"{self.bu_bolum_odulu:+.0f}  (Son: {son_odul_str})"),
                ("Animasyon hızı:", f"{self.adim_hizi} adım/sn"),
                ("Isı haritası (H):", "Açık" if self.isi_haritasi_acik else "Kapalı"),
            ]

        y = BILGI_ALAN.y + 84
        for etiket, deger in satirlar:
            sol = self.font_normal.render(etiket, True, RENK_METIN_SOLUK)
            sag = self.font_normal.render(deger, True, RENK_METIN)
            self.ekran.blit(sol, (BILGI_ALAN.x + 16, y))
            self.ekran.blit(sag, (BILGI_ALAN.right - 16 - sag.get_width(), y))
            y += 25

    def _ogrenme_egrisi_ciz(self) -> None:
        """Sağ alttaki öğrenme eğrisi grafiğini pygame ile çizer."""
        pygame.draw.rect(self.ekran, RENK_PANEL, GRAFIK_ALAN, border_radius=10)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, GRAFIK_ALAN, width=1, border_radius=10)

        baslik = self.font_alt_baslik.render("Öğrenme Eğrisi (Bölüm başına adım)", True, RENK_METIN)
        self.ekran.blit(baslik, (GRAFIK_ALAN.x + 14, GRAFIK_ALAN.y + 10))

        cizim = pygame.Rect(
            GRAFIK_ALAN.x + 44,
            GRAFIK_ALAN.y + 38,
            GRAFIK_ALAN.width - 58,
            GRAFIK_ALAN.height - 76,
        )
        pygame.draw.rect(self.ekran, RENK_ARKAPLAN, cizim, border_radius=6)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, cizim, width=1, border_radius=6)

        if not self.bolum_adimlari:
            bos = self.font_kucuk.render("Bölümler tamamlandıkça eğri burada çizilir.", True, RENK_METIN_SOLUK)
            self.ekran.blit(
                bos,
                (cizim.centerx - bos.get_width() // 2, cizim.centery - bos.get_height() // 2),
            )
            return

        adim_dizi = np.asarray(self.bolum_adimlari, dtype=np.float64)
        n = len(adim_dizi)
        y_maks = max(float(np.max(adim_dizi)), float(self.en_kisa_yol + 5), 10.0)

        # Yatay kılavuz çizgileri
        for oran in (0.25, 0.5, 0.75):
            gy = int(cizim.bottom - oran * cizim.height)
            pygame.draw.line(self.ekran, (38, 46, 62), (cizim.left + 1, gy), (cizim.right - 1, gy), 1)

        # Y ekseni etiketleri
        ust_yazi = self.font_kucuk.render(str(int(y_maks)), True, RENK_METIN_SOLUK)
        orta_yazi = self.font_kucuk.render(str(int(y_maks // 2)), True, RENK_METIN_SOLUK)
        alt_yazi = self.font_kucuk.render("0", True, RENK_METIN_SOLUK)
        self.ekran.blit(ust_yazi, (cizim.left - ust_yazi.get_width() - 6, cizim.top - 4))
        self.ekran.blit(orta_yazi, (cizim.left - orta_yazi.get_width() - 6, cizim.centery - 7))
        self.ekran.blit(alt_yazi, (cizim.left - alt_yazi.get_width() - 6, cizim.bottom - 10))

        # En kısa yol referans çizgisi (kesikli yeşil)
        if self.en_kisa_yol > 0:
            opt_y = int(cizim.bottom - (self.en_kisa_yol / y_maks) * (cizim.height - 6)) - 2
            for sx in range(cizim.left + 2, cizim.right - 4, 10):
                pygame.draw.line(self.ekran, RENK_YESIL, (sx, opt_y), (min(sx + 5, cizim.right - 2), opt_y), 1)

        # Hareketli ortalama hesapla
        pencere = min(25, max(1, n // 8))
        if pencere > 1:
            kumulatif = np.cumsum(np.insert(adim_dizi, 0, 0.0))
            baslangic_indeks = np.maximum(0, np.arange(n) - pencere + 1)
            sayilar = np.arange(n) - baslangic_indeks + 1
            hareketli_ort = (kumulatif[1:] - kumulatif[baslangic_indeks]) / sayilar
        else:
            hareketli_ort = adim_dizi

        # Çok uzun eğitimlerde çizimi hızlı tutmak için örnekle
        if n > 280:
            indeksler = np.linspace(0, n - 1, 280, dtype=int)
        else:
            indeksler = np.arange(n)

        ham_noktalar: list[tuple[int, int]] = []
        ort_noktalar: list[tuple[int, int]] = []
        payda = max(1, n - 1)
        for idx in indeksler:
            px = cizim.left + 3 + int((idx / payda) * (cizim.width - 6))
            py_ham = cizim.bottom - 3 - int((adim_dizi[idx] / y_maks) * (cizim.height - 6))
            py_ort = cizim.bottom - 3 - int((hareketli_ort[idx] / y_maks) * (cizim.height - 6))
            ham_noktalar.append((px, py_ham))
            ort_noktalar.append((px, py_ort))

        if len(ham_noktalar) >= 2:
            pygame.draw.lines(self.ekran, (82, 138, 198), False, ham_noktalar, 1)
            pygame.draw.lines(self.ekran, RENK_TURUNCU, False, ort_noktalar, 2)
        elif len(ham_noktalar) == 1:
            pygame.draw.circle(self.ekran, RENK_TURUNCU, ham_noktalar[0], 3)

        # X ekseni ve açıklama satırı
        x_bas = self.font_kucuk.render("1", True, RENK_METIN_SOLUK)
        x_son = self.font_kucuk.render(f"Bölüm {n}", True, RENK_METIN_SOLUK)
        self.ekran.blit(x_bas, (cizim.left, cizim.bottom + 4))
        self.ekran.blit(x_son, (cizim.right - x_son.get_width(), cizim.bottom + 4))

        lejan_y = GRAFIK_ALAN.bottom - 18
        self._lejan_ogesi_ciz(GRAFIK_ALAN.x + 44, lejan_y, (82, 138, 198), "Adım")
        self._lejan_ogesi_ciz(GRAFIK_ALAN.x + 115, lejan_y, RENK_TURUNCU, "Hareketli Ort.")
        self._lejan_ogesi_ciz(GRAFIK_ALAN.x + 235, lejan_y, RENK_YESIL, f"En Kısa ({self.en_kisa_yol})")

    def _lejan_ogesi_ciz(self, x: int, y: int, renk: tuple[int, int, int], etiket: str) -> None:
        pygame.draw.line(self.ekran, renk, (x, y + 6), (x + 14, y + 6), 2)
        yazi = self.font_kucuk.render(etiket, True, RENK_METIN_SOLUK)
        self.ekran.blit(yazi, (x + 19, y - 1))

    def _kontrol_cubugu_ciz(self) -> None:
        """Pencerenin altındaki klavye kontrolleri şeridini çizer."""
        pygame.draw.rect(self.ekran, RENK_PANEL, KONTROL_ALAN, border_radius=10)
        pygame.draw.rect(self.ekran, RENK_PANEL_KENAR, KONTROL_ALAN, width=1, border_radius=10)

        if self.sonuc_bekleniyor:
            satir_1 = (
                "Enter / Boşluk: Baştan Başla   |   Sol/Sağ: Düğme Seç   |   "
                "E: 500 Bölüm Hızlı Eğit   |   G: Öğrenilmiş Yol"
            )
            satir_2 = (
                "H: Isı Haritası   |   N: Yeni Labirent   |   Esc: Ana Menü"
            )
        elif self.mod == "elle":
            satir_1 = (
                "Ok Tuşları / WASD: Hareket   |   R / Enter: Yeniden Başla   |   "
                "M: Eğitim Modu   |   G: Öğrenilmiş Yol"
            )
            satir_2 = (
                "N: Yeni Labirent   |   H: Isı Haritası   |   Esc: Ana Menü"
            )
        else:
            satir_1 = (
                "Boşluk: Duraklat/Sürdür   |   +/−: Hız   |   E: 500 Bölüm Hızlı Eğit   |   "
                "G: Öğrenilmiş Yol   |   M: Elle Oyna (Ok Tuşları)"
            )
            satir_2 = (
                "H: Isı Haritası   |   N: Yeni Labirent   |   "
                "S/L: Kaydet/Yükle   |   R: Sıfırla   |   Esc: Ana Menü"
            )
        y1 = self.font_normal.render(satir_1, True, RENK_METIN)
        y2 = self.font_normal.render(satir_2, True, RENK_METIN_SOLUK)
        self.ekran.blit(y1, (KONTROL_ALAN.centerx - y1.get_width() // 2, KONTROL_ALAN.y + 13))
        self.ekran.blit(y2, (KONTROL_ALAN.centerx - y2.get_width() // 2, KONTROL_ALAN.y + 42))

    def calistir(self) -> None:
        """Ana oyun döngüsünü çalıştırır."""
        try:
            while self.calisiyor:
                dt = min(self.saat.tick(FPS) / 1000.0, 0.1)
                self._olaylari_isle()
                self._guncelle(dt)

                self.ekran.fill(RENK_ARKAPLAN)
                if self.mod == "menu":
                    self._menu_ciz()
                else:
                    self._labirenti_ciz()
                    self._bilgi_paneli_ciz()
                    self._ogrenme_egrisi_ciz()
                    self._kontrol_cubugu_ciz()

                pygame.display.flip()
        finally:
            pygame.quit()


def main() -> None:
    oyun = LabirentOyunu()
    oyun.calistir()


if __name__ == "__main__":
    main()
