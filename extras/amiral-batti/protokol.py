"""LAN komutlarını UTF-8 satırları olarak gönderir ve ayırır."""


def paketle(mesaj: str) -> bytes:
    metin = mesaj.replace("\r", " ").replace("\n", " ")
    return (metin + "\n").encode("utf-8")


class MesajOkuyucu:
    def __init__(self):
        self._tampon = bytearray()

    def besle(self, veri: bytes) -> list[str]:
        self._tampon.extend(veri)
        if b"\n" not in veri:
            return []
        satirlar = self._tampon.split(b"\n")
        self._tampon = satirlar.pop()
        return [satir.decode("utf-8") for satir in satirlar]
