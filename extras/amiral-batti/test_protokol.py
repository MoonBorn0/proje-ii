import socket
import tkinter as tk

from protokol import MesajOkuyucu, paketle


def test_birlesik_mesajlar():
    veri = paketle("RESULT 3 4 X_🚢") + paketle("WIN")
    assert MesajOkuyucu().besle(veri) == ["RESULT 3 4 X_🚢", "WIN"]


def test_emoji_ortasindan_bolunen_mesaj():
    okuyucu = MesajOkuyucu()
    veri = paketle("RESULT 3 4 X_🚢")
    kesim = veri.index("🚢".encode("utf-8")) + 2
    assert okuyucu.besle(veri[:kesim]) == []
    assert okuyucu.besle(veri[kesim:]) == ["RESULT 3 4 X_🚢"]


def test_sohbet_satir_sonlari():
    assert paketle("CHAT a\nb") == b"CHAT a b\n"
    assert MesajOkuyucu().besle(paketle("CHAT a\rb\nc")) == ["CHAT a b c"]


def test_yerel_tcp_baglantisi():
    okuyucu = MesajOkuyucu()
    mesajlar = []
    with socket.socket() as sunucu:
        sunucu.settimeout(5)
        sunucu.bind(("127.0.0.1", 0))
        sunucu.listen(1)
        with socket.create_connection(sunucu.getsockname(), timeout=5) as istemci:
            baglanti, _ = sunucu.accept()
            with baglanti:
                baglanti.sendall(paketle("RESULT 3 4 X_🚢"))
                baglanti.sendall(paketle("WIN"))
            while veri := istemci.recv(1024):
                mesajlar.extend(okuyucu.besle(veri))
    assert mesajlar == ["RESULT 3 4 X_🚢", "WIN"]


def test_oyun_ice_aktarilirken_pencere_acilmaz(monkeypatch):
    def pencere_yasak():
        raise AssertionError("İçe aktarım sırasında pencere açıldı.")

    monkeypatch.setattr(tk, "Tk", pencere_yasak)
    import amiral_batti

    assert amiral_batti.BattleshipGame
