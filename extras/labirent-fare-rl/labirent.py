"""Labirent ve Fare ortamı (pygame bağımsız).

Bu modül ızgara tabanlı labirent ortamını, hazır labirentleri,
özyinelemesiz yığın tabanlı DFS rastgele labirent üreticisini ve
BFS en kısa yol hesabını içerir.
"""

from __future__ import annotations

from collections import deque
import random

# Hücre sembolleri
DUVAR = "#"
BOS = "."
FARE = "F"
PEYNIR = "P"
KAPAN = "K"

# Eylem sabitleri: 0=yukarı, 1=sağ, 2=aşağı, 3=sol
EYLEM_YUKARI = 0
EYLEM_SAG = 1
EYLEM_ASAGI = 2
EYLEM_SOL = 3

EYLEM_YONLERI: tuple[tuple[int, int], ...] = (
    (-1, 0),  # 0: yukarı
    (0, 1),   # 1: sağ
    (1, 0),   # 2: aşağı
    (0, -1),  # 3: sol
)

EYLEM_ADLARI: tuple[str, ...] = ("Yukarı", "Sağ", "Aşağı", "Sol")

# Ödül sabitleri
ODUL_ADIM = -1      # Her geçerli adımda küçük ceza (kısa yolu teşvik eder)
ODUL_TEKRAR = -3    # Aynı bölümde gezilen bir hücreye dönüşte ek ceza
ODUL_DUVAR = -5     # Duvara veya sınır dışına çarpma cezası (fare yerinde kalır)
ODUL_KAPAN = -100   # Kapana yakalanma cezası (bölüm biter)
ODUL_PEYNIR = 100   # Peynire ulaşma ödülü (bölüm biter)

# Hazır labirent 1: 8x8, kolay, iki alternatif yol (en kısa yol 10 adım)
LABIRENT_1_METIN = """\
########
#F..#..#
#.#.#..#
#.#....#
#..##.##
##.#...#
#....#P#
########"""

# Hazır labirent 2: 12x12, daha zor, kapanlı (en kısa yol 18 adım)
LABIRENT_2_METIN = """\
############
#F..#......#
#.#.#.##K#.#
#.#...#..#.#
#.###.#.##.#
#...#....#.#
###.#.##.#.#
#K..#K.#...#
#.#.##.###.#
#.#....#K..#
#...##....P#
############"""

HAZIR_LABIRENTLER: dict[int, tuple[str, str]] = {
    1: ("1 - Kolay Labirent (8x8)", LABIRENT_1_METIN),
    2: ("2 - Kapanlı Labirent (12x12)", LABIRENT_2_METIN),
}


class Labirent:
    """Izgara tabanlı Labirent ve Fare pekiştirmeli öğrenme ortamı."""

    def __init__(self, metin: str, ad: str = "Özel Labirent") -> None:
        satirlar = [satir.strip() for satir in metin.strip().splitlines() if satir.strip()]
        if not satirlar:
            raise ValueError("Labirent metni boş olamaz.")

        sutun_sayisi = len(satirlar[0])
        if any(len(satir) != sutun_sayisi for satir in satirlar):
            raise ValueError("Labirentin tüm satırları aynı uzunlukta olmalıdır.")

        self.ad: str = ad
        self.izgara: list[list[str]] = [list(satir) for satir in satirlar]
        self.satir_sayisi: int = len(self.izgara)
        self.sutun_sayisi: int = sutun_sayisi

        baslangic: tuple[int, int] | None = None
        peynir: tuple[int, int] | None = None
        kapanlar: set[tuple[int, int]] = set()

        gecerli_karakterler = {DUVAR, BOS, FARE, PEYNIR, KAPAN}
        for r, satir in enumerate(self.izgara):
            for c, hucre in enumerate(satir):
                if hucre not in gecerli_karakterler:
                    raise ValueError(f"Geçersiz labirent karakteri: {hucre!r} ({r}, {c})")
                if hucre == FARE:
                    baslangic = (r, c)
                elif hucre == PEYNIR:
                    peynir = (r, c)
                elif hucre == KAPAN:
                    kapanlar.add((r, c))

        if baslangic is None:
            raise ValueError("Labirentte başlangıç noktası 'F' bulunamadı.")
        if peynir is None:
            raise ValueError("Labirentte peynir noktası 'P' bulunamadı.")

        self.baslangic: tuple[int, int] = baslangic
        self.peynir: tuple[int, int] = peynir
        self.kapanlar: set[tuple[int, int]] = kapanlar

        # Bölüm başına adım sınırı: toplam hücre sayısının 4 katı
        self.maks_adim: int = 4 * self.satir_sayisi * self.sutun_sayisi

        self.reset()

    @classmethod
    def hazir(cls, numara: int) -> "Labirent":
        """Hazır tanımlı labirentlerden birini döndürür (1 veya 2)."""
        if numara not in HAZIR_LABIRENTLER:
            gecerli = ", ".join(str(k) for k in sorted(HAZIR_LABIRENTLER))
            raise ValueError(f"Geçersiz hazır labirent numarası: {numara}. Geçerliler: {gecerli}")
        ad, metin = HAZIR_LABIRENTLER[numara]
        return cls(metin, ad=ad)

    @classmethod
    def rastgele(
        cls,
        genislik: int = 11,
        yukseklik: int = 11,
        tohum: int | None = None,
        kapan_sayisi: int = 0,
        ad: str | None = None,
    ) -> "Labirent":
        """Özyinelemesiz yığın tabanlı DFS (recursive backtracker) ile labirent üretir.

        F (1, 1) konumuna, P ise BFS ile F'ye en uzak oyulmuş hücreye yerleştirilir.
        Böylece F ve P arasında her zaman geçerli bir yol garanti edilir.
        """
        if genislik < 5 or yukseklik < 5:
            raise ValueError("Rastgele labirent için genişlik ve yükseklik en az 5 olmalıdır.")

        rng = random.Random(tohum)
        izgara = [[DUVAR for _ in range(genislik)] for _ in range(yukseklik)]

        # Yığın tabanlı DFS: tek koordinatlarda koridor oyar
        baslangic = (1, 1)
        izgara[1][1] = BOS
        yigin: list[tuple[int, int]] = [baslangic]
        dfs_yonleri = ((-2, 0), (0, 2), (2, 0), (0, -2))

        while yigin:
            r, c = yigin[-1]
            adaylar: list[tuple[int, int, int, int]] = []
            for dr, dc in dfs_yonleri:
                nr, nc = r + dr, c + dc
                if 1 <= nr < yukseklik - 1 and 1 <= nc < genislik - 1:
                    if izgara[nr][nc] == DUVAR:
                        adaylar.append((nr, nc, r + dr // 2, c + dc // 2))

            if adaylar:
                nr, nc, ara_r, ara_c = rng.choice(adaylar)
                izgara[ara_r][ara_c] = BOS
                izgara[nr][nc] = BOS
                yigin.append((nr, nc))
            else:
                yigin.pop()

        # BFS ile başlangıçtan en uzak geçilebilir hücreyi peynir noktası seç
        kuyruk: deque[tuple[int, int, int]] = deque([(1, 1, 0)])
        ziyaret: set[tuple[int, int]] = {(1, 1)}
        en_uzak = (1, 1)
        en_buyuk_mesafe = 0

        while kuyruk:
            r, c, mesafe = kuyruk.popleft()
            if mesafe > en_buyuk_mesafe:
                en_buyuk_mesafe = mesafe
                en_uzak = (r, c)
            for dr, dc in EYLEM_YONLERI:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < yukseklik
                    and 0 <= nc < genislik
                    and izgara[nr][nc] == BOS
                    and (nr, nc) not in ziyaret
                ):
                    ziyaret.add((nr, nc))
                    kuyruk.append((nr, nc, mesafe + 1))

        izgara[baslangic[0]][baslangic[1]] = FARE
        izgara[en_uzak[0]][en_uzak[1]] = PEYNIR

        # İstenirse yalnızca çıkmaz uçlara (F->P yolunu kesmeden) kapan yerleştir
        if kapan_sayisi > 0:
            cikmazlar: list[tuple[int, int]] = []
            for r in range(1, yukseklik - 1):
                for c in range(1, genislik - 1):
                    if izgara[r][c] != BOS:
                        continue
                    duvar_komsusu = sum(
                        1 for dr, dc in EYLEM_YONLERI if izgara[r + dr][c + dc] == DUVAR
                    )
                    if duvar_komsusu == 3:
                        cikmazlar.append((r, c))

            rng.shuffle(cikmazlar)
            for kr, kc in cikmazlar[:kapan_sayisi]:
                izgara[kr][kc] = KAPAN

        metin = "\n".join("".join(satir) for satir in izgara)
        etiket = ad or f"Rastgele Labirent ({genislik}x{yukseklik})"
        return cls(metin, ad=etiket)

    def reset(self) -> tuple[int, int]:
        """Ortamı yeni bölüm için sıfırlar ve başlangıç durumunu döndürür."""
        self.fare_konum = self.baslangic
        self.ziyaret_edilen: set[tuple[int, int]] = {self.baslangic}
        self.tekrar_sayisi = 0
        self.adim_sayisi = 0
        self.bitti = False
        return self.fare_konum

    def gidilmemis_eylemler(self, durum: tuple[int, int] | None = None) -> list[int]:
        """Bu bölümde gezilmemiş, güvenli komşulara götüren eylemleri döndürür."""
        r, c = self.fare_konum if durum is None else durum
        eylemler = []
        for eylem, (dr, dc) in enumerate(EYLEM_YONLERI):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < self.satir_sayisi and 0 <= nc < self.sutun_sayisi):
                continue
            if self.izgara[nr][nc] not in (DUVAR, KAPAN) and (nr, nc) not in self.ziyaret_edilen:
                eylemler.append(eylem)
        return eylemler

    def adim(self, eylem: int) -> tuple[tuple[int, int], int, bool]:
        """Verilen eylemi uygular ve (yeni_durum, odul, bitti) döndürür."""
        if eylem not in (EYLEM_YUKARI, EYLEM_SAG, EYLEM_ASAGI, EYLEM_SOL):
            raise ValueError(f"Geçersiz eylem: {eylem}. 0-3 arasında olmalıdır.")

        self.adim_sayisi += 1
        r, c = self.fare_konum
        dr, dc = EYLEM_YONLERI[eylem]
        nr, nc = r + dr, c + dc

        sinir_disi = not (0 <= nr < self.satir_sayisi and 0 <= nc < self.sutun_sayisi)
        if sinir_disi or self.izgara[nr][nc] == DUVAR:
            # Duvara çarpınca fare yerinde kalır ve ceza alır
            odul = ODUL_DUVAR
            bitti = self.adim_sayisi >= self.maks_adim
        else:
            self.fare_konum = (nr, nc)
            hucre = self.izgara[nr][nc]
            if hucre == PEYNIR:
                odul = ODUL_PEYNIR
                bitti = True
            elif hucre == KAPAN:
                odul = ODUL_KAPAN
                bitti = True
            else:
                odul = ODUL_ADIM
                if self.fare_konum in self.ziyaret_edilen:
                    odul += ODUL_TEKRAR
                    self.tekrar_sayisi += 1
                bitti = self.adim_sayisi >= self.maks_adim
            self.ziyaret_edilen.add(self.fare_konum)

        self.bitti = bitti
        return self.fare_konum, odul, bitti

    def en_kisa_yol_uzunlugu(self) -> int:
        """BFS ile F -> P arasındaki kapanlardan kaçınan en kısa adım sayısını döndürür.

        Yol bulunamazsa -1 döndürür.
        """
        kuyruk: deque[tuple[tuple[int, int], int]] = deque([(self.baslangic, 0)])
        ziyaret: set[tuple[int, int]] = {self.baslangic}

        while kuyruk:
            (r, c), mesafe = kuyruk.popleft()
            if (r, c) == self.peynir:
                return mesafe

            for dr, dc in EYLEM_YONLERI:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.satir_sayisi and 0 <= nc < self.sutun_sayisi):
                    continue
                if (nr, nc) in ziyaret:
                    continue
                hucre = self.izgara[nr][nc]
                if hucre in (DUVAR, KAPAN):
                    continue
                ziyaret.add((nr, nc))
                kuyruk.append(((nr, nc), mesafe + 1))

        return -1

    def metin_olarak(self) -> str:
        """Labirent ızgarasını çok satırlı metin olarak döndürür."""
        return "\n".join("".join(satir) for satir in self.izgara)
