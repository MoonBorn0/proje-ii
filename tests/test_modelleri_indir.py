"""modelleri_indir.py white-box testleri. Gerçek indirme yapılmaz; adımlar sahte fonksiyonlarla değiştirilir."""
import modelleri_indir as mi


def test_all_steps_ok_returns_zero(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(mi, "STEPS", [("A", lambda: calls.append("A")), ("B", lambda: calls.append("B"))])
    assert mi.main() == 0
    out = capsys.readouterr().out
    assert calls == ["A", "B"]
    assert "[tamam] A" in out and "[tamam] B" in out and "internetsiz çalışır" in out


def test_failed_step_does_not_stop_others(monkeypatch, capsys):
    calls = []

    def offline():
        raise OSError("internet yok")

    monkeypatch.setattr(mi, "STEPS", [("A", offline), ("B", lambda: calls.append("B"))])
    assert mi.main() == 1
    out = capsys.readouterr().out
    assert calls == ["B"]  # ilki inmese de ikincisi denenir
    assert "[HATA]  A: internet yok" in out and "1 model inemedi" in out
