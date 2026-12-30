"""Os pacotes têm de poder ser abertos após extracção, sem rede nem servidor."""

import hashlib
from zipfile import ZipFile

import pytest
from bs4 import BeautifulSoup

from biblioteca import actuacoes, catalogo, preparar


def test_pacotes_da_reitoria_respeitam_alinhamento_e_subcaminho(tmp_path, monkeypatch):
    evento = next(e for e in actuacoes.alinhamentos() if e["data"] == "2027-01-08")
    monkeypatch.setattr(actuacoes, "alinhamentos", lambda: [evento])
    cat = catalogo.carregar()
    prefixo = "/cancioneiro"
    site = tmp_path / prefixo.lstrip("/")
    pasta = tmp_path / actuacoes.url(evento, prefixo).lstrip("/")
    pasta.mkdir(parents=True)
    pagina = pasta / "index.html"
    pagina.write_text(actuacoes.pagina(evento["slug"], prefixo, cat.musicas))
    # Ficheiros sintéticos. Nem os dados dos originais nem a rede entram no teste.
    for entrada in evento["repertorio"]:
        for f in cat.musicas[entrada["slug"]].ficheiros:
            if f.caminho not in cat.config["drive_ficheiros"]:
                local = site / "material" / f.caminho
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_bytes(b"documento")
    audio = site / "material/audio/serenata-1992/bailados-do-minho.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"audio")

    preparar.publicar(site)
    opcoes = BeautifulSoup(pagina.read_text(), "html.parser").select(".preparar a[download]")
    assert len(opcoes) == 2
    assert "Documentos para 6 de 7 músicas" in opcoes[0].text
    assert "Sem ficheiros · Bailados do Minho" in opcoes[0].text
    assert "Ficheiros para 7 de 7 músicas" in opcoes[1].text
    assert "Só áudio · Bailados do Minho" in opcoes[1].text
    assert "Sem ficheiros" not in opcoes[1].text
    for com_audio, opcao in enumerate(opcoes):
        caminho, versao = opcao["href"].split("?v=")
        pacote = pasta / caminho
        assert pacote.parent == pasta and pacote.is_file()
        assert int(opcao["data-bytes"]) == pacote.stat().st_size
        assert opcao["data-sha256"] == hashlib.sha256(pacote.read_bytes()).hexdigest()
        assert opcao["data-sha256"].startswith(versao) and versao in opcao["download"]
        with ZipFile(pacote) as z:
            assert z.testzip() is None
            indice = BeautifulSoup(z.read("index.html").decode(), "html.parser")
            assert not indice.select("script, [src]")
            assert len(indice.select("ol li")) == 7
            assert "opcional" in indice.select("li")[5].text
            assert len(indice.select("ol li:has(a)")) == 6 + com_audio
            anexos = [a["href"] for a in indice.select("a")]
            assert sorted(anexos + ["index.html"]) == sorted(z.namelist())
            assert all("/" not in a for a in anexos)
            assert sum(a.endswith(".pdf") for a in anexos) == 7
            assert sum(a.endswith(".gp") for a in anexos) == 1
            assert sum(a.endswith(".mp3") for a in anexos) == com_audio
            assert bool(indice.select_one("li a[href$='.mp3']")) == bool(com_audio)

    audio.write_bytes(b"novo")
    preparar.publicar(site)
    revistas = BeautifulSoup(pagina.read_text(), "html.parser").select(".preparar a[download]")
    assert len(revistas) == 2
    assert revistas[0]["href"] == opcoes[0]["href"]
    assert revistas[1]["href"] != opcoes[1]["href"]


def test_pacote_muda_de_versao_apenas_ao_mudar_conteudo(tmp_path):
    ficheiro = tmp_path / "guia.pdf"
    ficheiro.write_bytes(b"original")
    evento = {"data": "2027-01-08", "titulo": "Ensaio & teste"}
    entradas = [("<teste>", "teste", [(ficheiro, "Guia", "PDF")])]

    def versao():
        return BeautifulSoup(preparar._painel(tmp_path, evento, entradas), "html.parser").a["data-sha256"]

    original = versao()
    ficheiro.touch()
    assert versao() == original
    ficheiro.write_bytes(b"revisto")
    assert versao() != original
    assert preparar._painel(tmp_path, evento, [("Teste", "teste", [])]) == ""


def test_cobertura_conta_posicoes_repetidas_e_escapa_excepcoes(tmp_path):
    pdf, audio = tmp_path / "guia.pdf", tmp_path / "voz.mp3"
    pdf.write_bytes(b"pdf")
    audio.write_bytes(b"mp3")
    evento = {"data": "2027-01-08", "titulo": "Ensaio"}
    anexos = [(pdf, "Guia", "PDF"), (audio, "Voz", "MP3")]
    entradas = [("A & B", "a", anexos), ("A & B (opcional)", "a", anexos), ("<C>", "c", [])]
    opcoes = BeautifulSoup(preparar._painel(tmp_path, evento, entradas), "html.parser").select("a")
    assert all("2 de 3 músicas" in a.text and "Sem ficheiros · <C>" in a.text for a in opcoes)
    assert "Também com áudio · A & B, A & B (opcional)" in opcoes[1].text
    assert "Só áudio" not in opcoes[1].text


def test_ficheiro_em_falta_ou_fora_do_material_nao_e_publicado(tmp_path):
    pasta = tmp_path / "material"
    pasta.mkdir()
    (tmp_path / "privado.pdf").write_bytes(b"teste")
    for caminho in ("inexistente.pdf", "../privado.pdf"):
        with pytest.raises(ValueError, match="material publicado"):
            preparar._local(pasta, caminho)
