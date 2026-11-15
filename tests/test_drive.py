from pathlib import Path

from biblioteca import drive

HTML = (Path(__file__).parent / "fixtures" / "drive_pasta.html").read_text(encoding="utf-8")


def test_interpretar():
    pasta, ficheiro, gdoc = drive.interpretar(HTML)
    assert (pasta.nome, pasta.id, pasta.tipo, pasta.resourcekey) == (
        "Essência",
        "0B6ulAAA",
        "pasta",
        "0-abcDEF",
    )
    assert (ficheiro.nome, ficheiro.id, ficheiro.tipo, ficheiro.resourcekey) == (
        "Essenciasung - Full Score-1.pdf",
        "1S2WX",
        "ficheiro",
        None,
    )
    assert (gdoc.nome, gdoc.tipo) == ("Cancioneiro [3ª Parte]", "gdoc")


def test_id_e_chave():
    url = "https://drive.google.com/drive/folders/0B6ul_x-1?resourcekey=0-k&usp=sharing"
    assert drive._id_e_chave(url) == ("0B6ul_x-1", "0-k")
    assert drive._id_e_chave("abc123") == ("abc123", None)


def test_url_descarga():
    pasta, ficheiro, gdoc = drive.interpretar(HTML)
    assert "id=1S2WX" in drive._url_descarga(ficheiro)
    assert drive._url_descarga(gdoc) == "https://docs.google.com/document/d/1drKc/export?format=pdf"


def test_percorrer_e_recursivo(monkeypatch):
    arvore = {
        "raiz": [
            drive.Entrada("A", "a", "pasta", "https://drive.google.com/drive/folders/a"),
            drive.Entrada("x.pdf", "x", "ficheiro", "u"),
        ],
        "a": [drive.Entrada("y.mp3", "y", "ficheiro", "u")],
    }
    monkeypatch.setattr(drive, "listar", lambda u: arvore[drive._id_e_chave(u)[0]])
    assert set(drive.percorrer("raiz", 1)) == {"A", "x.pdf"}
    assert isinstance(drive.percorrer("raiz", 2)["A"], dict)
    assert [c for c, _ in drive.ficheiros_recursivos("raiz")] == ["A/y.mp3", "x.pdf"]
    arvore["a"] = [drive.Entrada("../../Voz 1/2.pdf", "y", "ficheiro", "u")]
    assert [c for c, _ in drive.ficheiros_recursivos("raiz")] == ["A/..-..-Voz 1-2.pdf", "x.pdf"]
