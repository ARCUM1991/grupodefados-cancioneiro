from pathlib import Path

from biblioteca import cifras, percussao, tablaturas

YAML = """
kits:
  - nome: Kit mínimo
    instrumentos:
      - [1 cajón, preferencialmente o amarelo]
musicas:
  boemia:
    - [Cajón]
    - [Pandeiretas, evitar as boas]
  despedida: []
"""

PAGINA = "# Boémia\n\n<table class=\"ficha\"></table>\n\n## Material\n\n…\n\n## Notas\n"


def _dados(tmp_path: Path) -> percussao.Percussao:
    f = tmp_path / "percussao.yaml"
    f.write_text(YAML, encoding="utf-8")
    return percussao.carregar(f)


def test_seccao_de_percussao(tmp_path):
    d = _dados(tmp_path)
    s = percussao.seccao(d, "boemia", "/raiz")
    assert s.startswith("## Percussão {#percussao}")
    assert "<td>Pandeiretas</td><td>evitar as boas</td>" in s
    assert 'href="/raiz/instrumentos/percussao/"' in s
    assert "não leva percussão" in percussao.seccao(d, "despedida")
    assert percussao.seccao(d, "sonho") == ""


def test_percussao_antes_do_material(tmp_path):
    out = percussao.inserir(PAGINA, percussao.seccao(_dados(tmp_path), "boemia"))
    assert out.index("## Percussão") < out.index("## Material") < out.index("## Notas")
    assert percussao.inserir(PAGINA, "") == PAGINA
    assert percussao.carregar(tmp_path / "nao-existe.yaml").musicas == {}


def test_pagina_dos_kits(tmp_path):
    html = percussao.pagina(_dados(tmp_path), {"boemia": "Boémia", "despedida": "Despedida"})
    assert html.startswith("### Kit mínimo")
    assert '<a href="/musicas/boemia/#percussao">Boémia</a></td><td>Cajón, Pandeiretas</td>' in html
    assert "Sem percussão" in html
    assert html.index("Boémia") < html.index("Despedida")


def test_tablatura_depois_da_cifra(tmp_path):
    tab = "# Boémia - Tablatura (bandolim)\n<!-- marca -->\n\n```text\nE|5-4-|\n```\n"
    s = tablaturas.seccao(tab, "https://x/edit/tablatura.md")
    assert s.startswith("## Tablatura (bandolim) {#tablatura}")
    assert "<!--" not in s and "Corrigir a tablatura" in s
    assert '<div class="tablatura" markdown>' in s
    out = cifras.inserir(cifras.inserir(PAGINA, "## Cifra\n"), s)
    assert out.index("## Cifra") < out.index("## Tablatura") < out.index('<table class="ficha">')
    (tmp_path / "musicas/boemia").mkdir(parents=True)
    assert not tablaturas.tem_tablatura(tmp_path, "boemia")
    tablaturas.ficheiro(tmp_path, "boemia").write_text(tab, encoding="utf-8")
    assert tablaturas.tem_tablatura(tmp_path, "boemia")


def test_virgulas_a_mais_dao_erro(tmp_path):
    import pytest

    f = tmp_path / "p.yaml"
    f.write_text("musicas:\n  sonho:\n    - [Bombo, maceta, de pano]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="vírgulas a mais"):
        percussao.carregar(f)
