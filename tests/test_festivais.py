from pathlib import Path

from biblioteca import festivais

ANO = """# 2024

#### [XVI Ciclone - Festival Internacional de Tunas (2024)](./xvi-ciclone.md)

#### [6º Noites de Ronda (2024)](./6-noites-de-ronda.md)

Texto livre depois da lista.
"""

INDICE = """# Festivais

Introdução.

## [2024](./2024/index.md)

#### [XVI Ciclone - Festival (2024)](./2024/xvi-ciclone.md)

## Anos anteriores

- [2023](./2023/index.md)
- [2022](./2022/index.md)
"""


def _docs(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    pasta = docs / "actuacoes/festivais/2024"
    pasta.mkdir(parents=True)
    (pasta / "xvi-ciclone.md").write_text(
        '# XVI Ciclone\n\n![Icon]({{ image_poster_dir }}/2024/xvi-ciclone.jpg){width=500}\n',
        encoding="utf-8",
    )
    (pasta / "6-noites-de-ronda.md").write_text("# 6º Noites de Ronda\n\nSem cartaz.\n", encoding="utf-8")
    mini = docs / "_assets/images/posters/miniaturas/2024"
    mini.mkdir(parents=True)
    (mini / "xvi-ciclone.jpg").write_bytes(b"x")
    return docs


def test_nome_curto_e_url():
    assert festivais.nome_curto("XVI Ciclone - Festival Internacional (2024)") == ("XVI Ciclone", "2024")
    assert festivais.nome_curto("6º Noites de Ronda (2024)") == ("6º Noites de Ronda", "2024")
    assert festivais.nome_curto("XXVI - Festa Ibérica") == ("XXVI Festa Ibérica", "")
    assert festivais.nome_curto("XI - Padrecos (2024)") == ("XI Padrecos", "2024")
    assert festivais.url_de("./xvi-ciclone.md") == "xvi-ciclone/"
    assert festivais.url_de("./2024/xvi-ciclone.md") == "2024/xvi-ciclone/"
    assert festivais.url_de("./2023/index.md") == "2023/"


def test_pagina_de_ano(tmp_path: Path):
    docs = _docs(tmp_path)
    md = festivais.transformar(ANO, "actuacoes/festivais/2024/index.md", docs, "/raiz")
    assert md.count('<ul class="cartazes">') == 1
    # ordem da lista mantida; miniatura usada quando existe; sem cartaz mostra o nome
    assert md.index("XVI Ciclone") < md.index("6º Noites de Ronda")
    assert 'src="/raiz/_assets/images/posters/miniaturas/2024/xvi-ciclone.jpg"' in md
    assert '<span class="cartazes__sem" aria-hidden="true">6º Noites de Ronda</span>' in md
    assert md.count("6º Noites de Ronda") == 3  # na capa (não há cartaz), no cartão e no title
    assert 'href="xvi-ciclone/"' in md
    assert "#### [" not in md
    assert "Texto livre depois da lista." in md


def test_indice_principal(tmp_path: Path):
    docs = _docs(tmp_path)
    md = festivais.transformar(INDICE, "actuacoes/festivais/index.md", docs, "")
    assert '<ul class="cartazes">' in md and 'href="2024/xvi-ciclone/"' in md
    assert '<nav class="anos" aria-label="Festivais por ano"><a href="2023/">2023</a><a href="2022/">2022</a></nav>' in md
    assert "## Anos anteriores" in md  # o título fica


def test_outras_paginas_nao_mudam(tmp_path: Path):
    docs = _docs(tmp_path)
    assert festivais.transformar(ANO, "actuacoes/festivais/2024/xvi-ciclone.md", docs, "") == ANO
    assert festivais.transformar(ANO, "musicas/index.md", docs, "") == ANO


def test_texto_escapado(tmp_path: Path):
    docs = _docs(tmp_path)
    md = festivais.transformar(
        '#### [<b>X</b> - "Y" (2024)](./xvi-ciclone.md)\n', "actuacoes/festivais/2024/index.md", docs, ""
    )
    assert "<b>X</b>" not in md and "&lt;b&gt;X&lt;/b&gt;" in md


def test_cartazes_das_paginas_de_festival():
    """O caminho do cartaz leva '/' depois da macro e a imagem tem texto alternativo."""
    import re

    raiz = Path(__file__).resolve().parents[1] / "docs"
    paginas = [*(raiz / "actuacoes" / "festivais").glob("*/*.md"), raiz / "como-contribuir.md"]
    sem_barra, sem_alt = [], []
    for p in paginas:
        texto = p.read_text(encoding="utf-8")
        if re.search(r"\{\{\s*image_poster_dir\s*\}\}[^/\s]", texto):
            sem_barra.append(p.name)
        if re.search(r"!\[(?:Icon)?\]\(\{\{\s*image_poster_dir", texto):
            sem_alt.append(p.name)
    assert not sem_barra, f"caminho do cartaz sem '/': {sem_barra}"
    assert not sem_alt, f"cartaz sem texto alternativo: {sem_alt}"
