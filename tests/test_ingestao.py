import subprocess
from pathlib import Path

import pytest

from biblioteca import armazenamento, catalogo, ingestao, inventario
from biblioteca.catalogo import Catalogo, Ficheiro, Musica

INSTRUMENTOS = {
    "violoncelo": "Violoncelo",
    "vozes": "Vozes",
    "bandolim": "Bandolim",
    "contra-baixo": "Contra-baixo",
    "saxofone": "Saxofone",
    "trompete": "Trompete",
    "trombone": "Trombone",
}


def _cat() -> Catalogo:
    cat = Catalogo(instrumentos=dict(INSTRUMENTOS))
    cat.musicas["essencia"] = Musica(
        slug="essencia",
        titulo="Essência",
        drive=["Partituras/Essência", "GUIAS/Bandolim/Essência", "GUIAS/Vozes/Essência"],
    )
    cat.origem_ficheiros["essencia"] = "essencia"
    return cat


# ------------------------------------------------------------- armazenamento


def test_local(tmp_path: Path):
    origem = tmp_path / "a.pdf"
    origem.write_bytes(b"pdf")
    a = armazenamento.Local(tmp_path / "armazem")
    assert a.listar() == [] and not a.existe("musicas/x/a.pdf")
    a.carregar(origem, "musicas/x/partitura/a.pdf")
    assert a.existe("musicas/x/partitura/a.pdf")
    assert a.listar() == ["musicas/x/partitura/a.pdf"]
    with pytest.raises(armazenamento.JaExiste):
        a.carregar(origem, "musicas/x/partitura/a.pdf")


def test_azure_argumentos(monkeypatch, tmp_path: Path):
    chamadas = []

    def falso(comando, capture_output, text):
        chamadas.append(comando)
        saida = "true\n" if "exists" in comando else "a/b.pdf\nc/d.mp3\n"
        return subprocess.CompletedProcess(comando, 0, saida, "")

    monkeypatch.setattr(subprocess, "run", falso)
    a = armazenamento.Azure("conta", "material")
    assert a.existe("a/b.pdf") is True
    assert a.listar() == ["a/b.pdf", "c/d.mp3"]
    (tmp_path / "x.mp3").write_bytes(b"mp3")
    a.carregar(tmp_path / "x.mp3", "musicas/x/audio/x.mp3")
    carga = chamadas[-1]
    assert carga[:4] == ["az", "storage", "blob", "upload"]
    for par in (
        ["--overwrite", "false"],
        ["--content-type", "audio/mpeg"],
        ["--content-disposition", "attachment"],
        ["--auth-mode", "login"],
        ["--account-name", "conta"],
        ["--container-name", "material"],
    ):
        i = carga.index(par[0])
        assert carga[i + 1] == par[1]
    assert "immutable" in carga[carga.index("--content-cache-control") + 1]


def test_azure_erros(monkeypatch, tmp_path: Path):
    def existe(comando, capture_output, text):
        return subprocess.CompletedProcess(comando, 1, "", "ErrorCode:BlobAlreadyExists")

    (tmp_path / "x").write_bytes(b"x")
    monkeypatch.setattr(subprocess, "run", existe)
    with pytest.raises(armazenamento.JaExiste):
        armazenamento.Azure("c", "m").carregar(tmp_path / "x", "a/b")

    def sem_az(comando, capture_output, text):
        raise FileNotFoundError("az")

    monkeypatch.setattr(subprocess, "run", sem_az)
    with pytest.raises(armazenamento.ErroArmazenamento, match="não está instalada"):
        armazenamento.Azure("c", "m").listar()


def test_de_config(tmp_path):
    assert isinstance(armazenamento.de_config({"armazenamento": {"tipo": "local", "raiz": str(tmp_path)}}), armazenamento.Local)
    assert isinstance(armazenamento.de_config({"armazenamento": {"tipo": "azure", "conta": "c", "contentor": "m"}}), armazenamento.Azure)
    with pytest.raises(armazenamento.ErroArmazenamento):
        armazenamento.de_config({})


# ------------------------------------------------------------------ ingestão


@pytest.mark.parametrize(
    "origem,esperado",
    [
        ("Partituras/Essência/Essenciasung - Full Score.pdf", ("partitura", None, None)),
        ("Partituras/Essência/Essenciasung - Sax Tenor 1.pdf", ("guia", "saxofone", None)),
        ("Partituras/Essência/Essenciasung - Trompete 2.pdf", ("guia", "trompete", None)),
        ("Partituras/Essência/Essenciasung.mp3", ("audio", None, None)),
        ("GUIAS/Bandolim/Essência/essencia.pdf", ("guia", "bandolim", None)),
        ("GUIAS/Bandolim/Essência/audio.mp3", ("guia", "bandolim", None)),
        ("GUIAS/Vozes/Sonho/sonho_voz_medio_baixo.mp3", ("guia", "vozes", "medio-baixo")),
        ("GUIAS/Vozes/Sonho/sonho_voz_baixo.mp3", ("guia", "vozes", "baixo")),
        ("GUIAS/Vozes/Sonho/sonho_vozes.mp3", ("guia", "vozes", None)),
        ("GUIAS/Vozes/Sonho/[Baixos]Sonho.m4a", ("guia", "vozes", "baixo")),
        ("GUIAS/Contra-baixo/Fim/fim.pdf", ("guia", "contra-baixo", None)),
        ("GUIAS/Bandolim/Tablaturas/Fim/fim.gp5", ("tablatura", "bandolim", None)),
        ("Pautas/Desejo/desejo.mscz", ("partitura", None, None)),
        ("Pautas/Desejo/notas.docx", ("outro", None, None)),
        ("Partituras/Amor a Portugal/Amor a Portugal - Bandolim 1 Tab.pdf", ("tablatura", "bandolim", None)),
        ("Partituras/Una/Una-Furtiva-Lagrima-bandolim-1-tab..pdf", ("tablatura", "bandolim", None)),
        ("Partituras/Amor a Portugal/Amor a Portugal - Contra.mp3", ("guia", "contra-baixo", None)),
        ("Partituras/Porque/Porque.mid", ("partitura", None, None)),
        ("Partituras/Bacchanalia/bachannalia.xml", ("partitura", None, None)),
        ("GUIAS/Vozes/X/x.aac", ("guia", "vozes", None)),
        ("GUIAS/Vozes/Ai Coração/ai coração - MB.aac", ("guia", "vozes", "medio-baixo")),
        ("GUIAS/Vozes/Ai Coração/ai coração - B.aac", ("guia", "vozes", "baixo")),
        ("GUIAS/Vozes/Festa dos Vencidos/Médios Altos/2.MOV", ("guia", "vozes", "medio-alto")),
        ("Partituras/Desejo/DESEJO Violoncello 1, Violoncello 2.pdf", ("guia", "violoncelo", None)),
        ("Partituras/Bacchanalia/Cordas/Baixo Acustico.pdf", ("guia", "contra-baixo", None)),
        ("Partituras/Porque/Porque.musicxml", ("partitura", None, None)),
    ],
)
def test_classificar(origem, esperado):
    assert ingestao.classificar(origem, _cat()) == esperado


def _ficheiros(tmp_path: Path, nomes: dict[str, bytes]) -> list[tuple[Path, str]]:
    pares = []
    for i, (origem, conteudo) in enumerate(nomes.items()):
        p = tmp_path / "dl" / str(i) / origem.split("/")[-1]
        p.parent.mkdir(parents=True)
        p.write_bytes(conteudo)
        pares.append((p, origem))
    return pares


def test_propor_titulos_caminhos_e_duplicados(tmp_path: Path):
    pares = _ficheiros(
        tmp_path,
        {
            "Partituras/Essência/Essenciasung - Full Score.pdf": b"score",
            "Partituras/Essência/Essenciasung - Full Score-1.pdf": b"score",
            "Partituras/Essência/Essenciasung - Trompete 1.pdf": b"t1",
            "Partituras/Essência/Essenciasung.mp3": b"mp3",
        },
    )
    ps = {p.origem_drive.split("/")[-1]: p for p in ingestao.propor("essencia", pares, _cat())}
    # conteúdo igual: fica o primeiro por ordem de nome, o outro é ignorado
    ignorados = [p for p in ps.values() if p.ignorar]
    assert len(ignorados) == 1 and "conteúdo igual" in ignorados[0].ignorar
    t = ps["Essenciasung - Trompete 1.pdf"]
    assert (t.titulo, t.caminho) == (
        "Trompete 1",
        "musicas/essencia/guias/trompete/essenciasung-trompete-1.pdf",
    )
    assert ps["Essenciasung.mp3"].caminho == "musicas/essencia/audio/essenciasung.mp3"


def test_propor_desambigua_nomes_que_colidem(tmp_path: Path):
    pares = _ficheiros(
        tmp_path,
        {
            "GUIAS/Bandolim/Essência/Guia.pdf": b"a",
            "GUIAS/Bandolim/Essência/v2/guia.PDF": b"b",
        },
    )
    caminhos = sorted(p.caminho for p in ingestao.propor("essencia", pares, _cat()))
    assert caminhos == [
        "musicas/essencia/guias/bandolim/guia-2.pdf",
        "musicas/essencia/guias/bandolim/guia.pdf",
    ]


def test_aplicar_ponta_a_ponta(tmp_path: Path):
    cat = _cat()
    raiz_cat, raiz_docs = tmp_path / "catalogo", tmp_path / "docs"
    (raiz_cat).mkdir()
    (raiz_cat / "instrumentos.yaml").write_text(
        "\n".join(f"{k}: {v}" for k, v in INSTRUMENTOS.items()), encoding="utf-8"
    )
    armazem = armazenamento.Local(tmp_path / "armazem")
    pares = _ficheiros(
        tmp_path,
        {
            "Partituras/Essência/Essenciasung - Full Score.pdf": b"score",
            "GUIAS/Bandolim/Essência/essencia.pdf": b"bandolim",
        },
    )
    propostas = ingestao.propor("essencia", pares, cat)
    m = ingestao.aplicar(propostas, "essencia", cat, armazem, raiz_cat, raiz_docs)

    assert len(m.ficheiros) == 2
    assert m.drive == ["GUIAS/Vozes/Essência"]  # as pastas ingeridas saem da lista
    assert armazem.listar() == [f.caminho for f in sorted(m.ficheiros, key=lambda f: f.caminho)]
    pagina = (raiz_docs / "musicas/essencia/index.md").read_text(encoding="utf-8")
    assert pagina.startswith("# Essência") and "{{ material() }}" in pagina

    recarregado = catalogo.carregar(raiz_cat)
    assert catalogo.validar(recarregado) == []
    assert recarregado.musicas["essencia"] == m

    # segunda corrida: nada de novo, nada falha
    de_novo = ingestao.propor("essencia", pares, recarregado)
    assert all(p.ignorar == "já está no catálogo" for p in de_novo)
    ingestao.aplicar(de_novo, "essencia", recarregado, armazem, raiz_cat, raiz_docs)
    assert len(recarregado.musicas["essencia"].ficheiros) == 2


def test_aplicar_nunca_sobrepoe_e_nao_mexe_na_pagina(tmp_path: Path):
    """Um ficheiro que já está no armazenamento mas não no catálogo (ingestão
    interrompida): se for igual adopta-se, se for diferente o novo ganha outro nome."""
    armazem = armazenamento.Local(tmp_path / "armazem")
    (tmp_path / "docs/musicas/essencia").mkdir(parents=True)
    pagina = tmp_path / "docs/musicas/essencia/index.md"
    pagina.write_text("texto escrito à mão", encoding="utf-8")
    pares = _ficheiros(tmp_path, {"GUIAS/Bandolim/Essência/essencia.pdf": b"novo"})
    destino = "musicas/essencia/guias/bandolim/essencia.pdf"

    # igual: adopta
    armazem.carregar(pares[0][0], destino)
    cat = _cat()
    m = ingestao.aplicar(ingestao.propor("essencia", pares, cat), "essencia", cat, armazem, tmp_path / "c1", tmp_path / "docs")
    assert [f.caminho for f in m.ficheiros] == [destino] and armazem.listar() == [destino]

    # diferente: o que lá estava fica intacto, o novo vai para -2
    (armazem.raiz / destino).write_bytes(b"antigo")
    cat = _cat()
    m = ingestao.aplicar(ingestao.propor("essencia", pares, cat), "essencia", cat, armazem, tmp_path / "c2", tmp_path / "docs")
    assert [f.caminho for f in m.ficheiros] == ["musicas/essencia/guias/bandolim/essencia-2.pdf"]
    assert (armazem.raiz / destino).read_bytes() == b"antigo"
    assert pagina.read_text(encoding="utf-8") == "texto escrito à mão"


def test_slug_invalido_nao_escreve_nada(tmp_path: Path):
    cat = Catalogo(instrumentos=dict(INSTRUMENTOS))
    armazem = armazenamento.Local(tmp_path / "armazem")
    pares = _ficheiros(tmp_path, {"Partituras/X/a.pdf": b"a"})
    for slug in ("../../fora", "Essência"):
        propostas = ingestao.propor(slug, pares, cat)
        with pytest.raises(ValueError):
            ingestao.aplicar(propostas, slug, cat, armazem, tmp_path / "c", tmp_path / "d", titulo="X")
    assert armazem.listar() == [] and not (tmp_path / "c").exists() and not (tmp_path / "fora.yaml").exists()


def test_aplicar_musica_nova_precisa_de_titulo(tmp_path: Path):
    cat = Catalogo(instrumentos=dict(INSTRUMENTOS))
    with pytest.raises(ValueError):
        ingestao.aplicar([], "nova", cat, armazenamento.Local(tmp_path), tmp_path, tmp_path)
    m = ingestao.aplicar([], "nova", cat, armazenamento.Local(tmp_path), tmp_path / "c", tmp_path / "d", titulo="Nova")
    assert m.titulo == "Nova" and (tmp_path / "c/musicas/nova.yaml").exists()


# ---------------------------------------------------------------- inventário


def test_chave():
    assert inventario.chave("O Sonho") == inventario.chave("Sonho") == "sonho"
    assert inventario.chave("Geres Tónico") == inventario.chave("Gerês Tónico")
    assert inventario.chave("A Flor e o Espinho") == "flor-e-o-espinho"
    assert inventario.chave("A") == "a"


def test_construir_junta_variantes_e_respeita_existentes():
    existentes = {
        "sonho": Musica(
            slug="sonho",
            titulo="Sonho",
            estado="repertorio",
            ficheiros=[Ficheiro("guia", "x", "musicas/sonho/guias/vozes/x.mp3", "vozes", origem="GUIAS/Vozes/Sonho/x.mp3")],
        ),
        "do-menor-entunado": Musica(slug="do-menor-entunado", titulo="Dó Menor Entunado"),
    }
    caminhos = [
        "GUIAS/Bandolim/Sonho",
        "GUIAS/Vozes/Sonho",  # já ingerida: não volta a entrar em drive
        "Pautas/O Sonho",
        "GUIAS/Bandolim/Geres Tónico",
        "Partituras/Gerês Tónico",
        "Pautas/Geres Tónico",
        "GUIAS/Bandolim/Dó Menor",
        "GUIAS/Bandolim/Tablaturas",
        "GUIAS/Bandolim/Missa",
        "Partituras/[IMPRIMIR]",
        "GUIAS/Hino do Braga",
    ]
    alteradas = {
        m.slug: m
        for m in inventario.construir(
            caminhos, existentes, {"bandolim": "Bandolim", "vozes": "Vozes"}, {"do-menor": "do-menor-entunado"}
        )
    }
    assert set(alteradas) == {"sonho", "geres-tonico", "do-menor-entunado", "hino-do-braga"}
    sonho = alteradas["sonho"]
    assert sonho.drive == ["GUIAS/Bandolim/Sonho", "Pautas/O Sonho"]
    assert sonho.nomes_alternativos == ["O Sonho"]
    assert sonho.estado == "repertorio" and len(sonho.ficheiros) == 1
    geres = alteradas["geres-tonico"]
    assert geres.titulo == "Gerês Tónico" and geres.nomes_alternativos == ["Geres Tónico"]
    assert len(geres.drive) == 3
    assert alteradas["do-menor-entunado"].nomes_alternativos == ["Dó Menor"]
    assert alteradas["hino-do-braga"].drive == ["GUIAS/Hino do Braga"]

    # idempotente: correr outra vez não altera nada
    todos = {**existentes, **alteradas}
    assert inventario.construir(caminhos, todos, {"bandolim": "Bandolim", "vozes": "Vozes"}, {"do-menor": "do-menor-entunado"}) == []


def test_extensao_por_conteudo(tmp_path: Path):
    casos = {
        "pdf": b"%PDF-1.4 ...",
        "mp3": b"ID3\x04\x00" + b"\x00" * 20,
        "mov": b"\x00\x00\x00\x14ftypqt  \x00\x00",
        "m4a": b"\x00\x00\x00\x20ftypM4A \x00\x00",
        "mp4": b"\x00\x00\x00\x20ftypisom\x00\x00",
        "3gp": b"\x00\x00\x00\x18ftyp3gp4\x00\x00",
        "wav": b"RIFF\x00\x00\x00\x00WAVEfmt ",
        "": b"texto qualquer",
    }
    for esperado, conteudo in casos.items():
        f = tmp_path / f"f{esperado}"
        f.write_bytes(conteudo)
        assert ingestao.extensao_por_conteudo(f) == esperado


def test_propor_sem_extensao_e_ficheiros_de_sistema(tmp_path: Path):
    pares = _ficheiros(
        tmp_path,
        {
            "GUIAS/Bandolim/Essência/Final": b"\x00\x00\x00\x14ftypqt  \x00\x00",
            "GUIAS/Bandolim/Essência/.DS_Store": b"lixo",
        },
    )
    ps = {p.origem_drive.split("/")[-1]: p for p in ingestao.propor("essencia", pares, _cat())}
    assert ps["Final"].caminho == "musicas/essencia/guias/bandolim/final.mov"
    assert (ps["Final"].tipo, ps["Final"].instrumento) == ("guia", "bandolim")
    assert ps["Final"].origem_drive == "GUIAS/Bandolim/Essência/Final"  # a origem real não muda
    assert ps[".DS_Store"].ignorar == "ficheiro de sistema"


def test_aplicar_da_pastas_percorridas_como_tratadas(tmp_path: Path):
    cat = _cat()
    m = ingestao.aplicar(
        [], "essencia", cat, None, tmp_path / "c", tmp_path / "d",
        pastas=["GUIAS/Vozes/Essência"],
    )  # fmt: skip
    assert m.drive == ["Partituras/Essência", "GUIAS/Bandolim/Essência"]


def test_nome_blob_com_extensao_longa():
    from biblioteca.nomes import nome_blob
    assert nome_blob("Porque-Bandolim_1.musicxml") == "porque-bandolim-1.musicxml"


def test_afinar_titulos():
    from types import SimpleNamespace as F
    itens = [
        F(titulo="IMG 8456", instrumento="bandolim", voz=None, origem="GUIAS/Bandolim/Festa/IMG_8456.MOV"),
        F(titulo="IMG 8457", instrumento="bandolim", voz=None, origem="GUIAS/Bandolim/Festa/IMG_8457.MOV"),
        F(titulo="IMG 0026", instrumento="cavaquinho", voz=None, origem="GUIAS/Cavaquinho/Essência/IMG_0026.MOV"),
        F(titulo="2", instrumento="vozes", voz="baixo", origem="GUIAS/Vozes/Festa/Baixos/2.MOV"),
        F(titulo="1", instrumento="vozes", voz="baixo", origem="GUIAS/Vozes/Festa/Baixos/1.MOV"),
        F(titulo="MB", instrumento="vozes", voz="medio-baixo", origem="GUIAS/Vozes/Ai/ai - MB.aac"),
        F(titulo="3", instrumento="violino", voz=None, origem="GUIAS/Violino/Donzela/3.jpg"),
        F(titulo="Trompete 1", instrumento="trompete", voz=None, origem="Partituras/X/X - Trompete 1.pdf"),
        F(titulo="Gº", instrumento="guitarras", voz=None, origem="GUIAS/Guitarras/X/Gº.PNG"),
    ]
    ingestao.afinar_titulos(itens)
    assert [i.titulo for i in itens] == [
        "Vídeo 1", "Vídeo 2", "Vídeo", "Baixos 2", "Baixos 1", "Médios baixos",
        "Página 3", "Trompete 1", "Gº",
    ]
