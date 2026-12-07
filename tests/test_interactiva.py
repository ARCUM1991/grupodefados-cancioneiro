from pathlib import Path

import yaml

from biblioteca import catalogo, interactiva, pagina_musica
from biblioteca.catalogo import Catalogo, Ficheiro, Musica

XML = "musicas/porque/outros/porque.musicxml"
PDF = "musicas/porque/partitura/porque.pdf"


def _cat(interactiva_em: str = XML) -> Catalogo:
    cat = Catalogo(config={"base_url": "https://armazem/material"}, instrumentos={"bandolim": "Bandolim"})
    cat.musicas["porque"] = Musica(
        slug="porque",
        titulo='Porque "sim"',
        ficheiros=[
            Ficheiro(tipo="partitura", titulo="Porque", caminho=XML),
            Ficheiro(tipo="partitura", titulo="Porque", caminho=PDF),
        ],
        partitura_interactiva=interactiva_em,
    )
    cat.origem_ficheiros["porque"] = "porque"
    return cat


def test_pagina_aponta_para_o_ficheiro(monkeypatch):
    monkeypatch.delenv("BIBLIOTECA_BASE_URL", raising=False)
    s = interactiva.pagina(_cat(), "porque")
    cabecalho, corpo = s.split("\n---\n", 1)
    meta = yaml.safe_load(cabecalho.removeprefix("---\n"))
    assert meta["title"] == 'Porque "sim" · Partitura interactiva'  # aspas não partem o YAML
    assert meta["hide"] == ["navigation", "toc", "path", "footer"]
    assert meta["search"] == {"exclude": True}
    assert f'data-ficheiro="https://armazem/material/{XML}"' in corpo
    assert 'data-titulo="Porque &quot;sim&quot;"' in corpo
    assert '<a class="pp__voltar" href="../"' in corpo  # volta à página da música
    assert "<h1" in corpo  # o Material não acrescenta outro título
    assert "descarrega o MUSICXML" in corpo  # sem JavaScript, fica a ligação


def test_pagina_gerada_ao_lado_da_musica():
    m = _cat().musicas["porque"]
    assert interactiva.src_pagina(m) == "musicas/porque/partitura.md"
    m.pagina = "labs/musicas/porque/index.md"
    assert interactiva.src_pagina(m) == "labs/musicas/porque/partitura.md"


def test_seccao_leva_a_pagina():
    s = interactiva.seccao(_cat(), "porque")
    assert s.startswith("## Partitura interactiva {#tocar}")
    assert 'href="partitura/"' in s


def test_sem_partitura_interactiva_nao_ha_seccao():
    assert interactiva.seccao(_cat(""), "porque") == ""
    assert interactiva.pagina(_cat(""), "porque") == ""
    assert interactiva.seccao(_cat(), "nao-existe") == ""


def test_validar_partitura_interactiva():
    assert catalogo.validar(_cat()) == []
    erros = catalogo.validar(_cat("musicas/porque/outros/outra.musicxml"))
    assert any("não é nenhum dos ficheiros" in e for e in erros)
    erros = catalogo.validar(_cat(PDF))
    assert any("tem de ser musicxml" in e and ".pdf" in e for e in erros)


def test_guardar_mantem_a_partitura_interactiva(tmp_path: Path):
    cat = _cat()
    catalogo.guardar_musica(tmp_path, cat.musicas["porque"])
    lida = catalogo.carregar(tmp_path).musicas["porque"]
    assert lida.partitura_interactiva == XML


def test_atalho_para_a_partitura_interactiva():
    pagina = "## Cifra {#cifra}\n\n…\n\n## Partitura interactiva {#tocar}\n\n…\n"
    out = pagina_musica.atalhos(pagina)
    assert out.index('href="#cifra"') < out.index('href="#tocar"') and ">Tocar</a>" in out


def test_catalogo_real_tem_partituras_interactivas():
    cat = catalogo.carregar("catalogo")
    assert catalogo.validar(cat) == []
    assert interactiva.ficheiro(cat, "cancao-das-lagrimas").extensao in catalogo.EXTENSOES_INTERACTIVA


def test_por_instrumento_vem_depois_da_partitura_interactiva():
    from biblioteca import percussao

    pagina = "# Porque\n\n## Partitura interactiva {#tocar}\n\n…\n\n## Partitura {#partitura}\n\n…\n"
    out = percussao.inserir(pagina, "## Por instrumento\n")
    assert out.index("## Partitura interactiva") < out.index("## Por instrumento") < out.index("## Partitura {")


def test_hook_gera_a_pagina_da_partitura(tmp_path, monkeypatch):
    import importlib.util

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files

    spec = importlib.util.spec_from_file_location("hook", "hooks/partituras_interactivas.py")
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    config = MkDocsConfig()
    config.load_dict({"site_name": "x", "docs_dir": str(tmp_path), "site_dir": str(tmp_path / "site")})
    config.validate()
    config.plugins._current_plugin = "partituras_interactivas"  # o MkDocs põe isto quando corre o hook
    files = hook.on_files(Files([]), config)
    f = files.get_file_from_path("musicas/cancao-das-lagrimas/partitura.md")
    assert f is not None and f.url == "musicas/cancao-das-lagrimas/partitura/"
    assert "partitura-interactiva" in f.content_string
    assert f.edit_uri is None  # gerada: sem botão "editar"


def test_o_que_vai_na_ligacao_esta_documentado():
    """O leitor lê estes parâmetros da ligação partilhada, escreve-os em «Partilhar»
    e o guia explica-os: os três sítios têm de falar dos mesmos."""
    js = Path("docs/_assets/javascripts/partitura.js").read_text(encoding="utf-8")
    guia = Path("docs/como-contribuir.md").read_text(encoding="utf-8")
    for parametro in ("ver", "modo", "ouvir", "solo", "mudo", "vol", "vel", "compassos", "metro", "contagem"):
        assert f'params.get("{parametro}")' in js, f"o leitor não lê «{parametro}»"
        assert f'p.set("{parametro}"' in js, f"«Partilhar» não escreve «{parametro}»"
        assert f"`{parametro}=" in guia, f"o guia não explica «{parametro}»"


def test_musicas_ligadas_apontam_para_ficheiros_que_o_leitor_le():
    cat = catalogo.carregar("catalogo")
    ligadas = {s for s, m in cat.musicas.items() if m.partitura_interactiva}
    assert {"canto-de-amor", "cancao-das-lagrimas"} <= ligadas
    for slug in ligadas:
        assert interactiva.ficheiro(cat, slug).extensao in catalogo.EXTENSOES_INTERACTIVA
        assert "partitura-interactiva" in interactiva.pagina(cat, slug)
