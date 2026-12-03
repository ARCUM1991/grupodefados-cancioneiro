import re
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


def test_discografia(tmp_path):
    from biblioteca import discografia

    f = tmp_path / "d.yaml"
    f.write_text(
        "albuns:\n"
        "  - {titulo: Velho, ano: 2000, spotify: AAAAAAAAAAAA, faixas: [{titulo: Sonho, spotify: BBBBBBBBBBBB, duracao: '2:51', slug: sonho}]}\n"
        "  - {titulo: Novo, ano: 2014, formato: CD, capa: discografia/novo.webp, ficha: {Estúdio: Alguém}, spotify: CCCCCCCCCCCC, faixas: [{titulo: Sonho, spotify: DDDDDDDDDDDD, slug: sonho}, {titulo: Outra, spotify: EEEEEEEEEEEE}]}\n",
        encoding="utf-8",
    )
    albuns = discografia.carregar(f)
    assert [a.titulo for a in albuns] == ["Novo", "Velho"]
    # a capa: caminho dentro de _assets/images/ (descarregada para o site, não vem do Spotify)
    assert [a.capa for a in albuns] == ["discografia/novo.webp", ""]
    html = discografia.pagina(albuns, "/r")
    assert html.index("## Novo (2014)") < html.index("## Velho (2000)")
    assert 'data-tipo="album" data-id="CCCCCCCCCCCC" data-titulo="Novo"' in html
    assert "<tr><th>Formato</th><td>CD</td></tr><tr><th>Estúdio</th><td>Alguém</td></tr>" in html
    assert html.count('class="ficha"') == 1  # o álbum sem ficha não tem tabela
    assert '<a href="/r/musicas/sonho/">Sonho</a>' in html and "<span class=\"discografia__faixa\">Outra</span>" in html
    s = discografia.seccao(albuns, "sonho")
    assert s.index("Novo (2014)") < s.index("Velho (2000)")
    assert discografia.seccao(albuns, "fim") == ""
    # a faixa com o nome da música: só o álbum e o ano
    s = discografia.seccao(albuns, "sonho", nomes=["Sonho", "O Sonho"])
    assert '<a href="https://open.spotify.com/track/DDDDDDDDDDDD">Novo (2014)</a>' in s and "Sonho</a>" not in s


def test_sem_cartao_da_faixa_tira_so_o_da_mesma_faixa():
    from biblioteca import discografia

    cartao = '<div class="spotify" data-tipo="track" data-id="AAAAAAAAAAAAAAAAAAAAAA"><a href="https://open.spotify.com/track/AAAAAAAAAAAAAAAAAAAAAA">Ouvir no Spotify</a></div>\n'
    outro = cartao.replace("AAAAAAAAAAAAAAAAAAAAAA", "BBBBBBBBBBBBBBBBBBBBBB")
    md = "# T\n\n" + cartao + "\n" + outro + "\n## Cifra\n"
    out = discografia.sem_cartao_da_faixa(md, "AAAAAAAAAAAAAAAAAAAAAA")
    assert "AAAAAAAAAAAAAAAAAAAAAA" not in out and "BBBBBBBBBBBBBBBBBBBBBB" in out
    assert out == "# T\n\n" + outro + "\n## Cifra\n"
    assert discografia.sem_cartao_da_faixa(md, "") == md


def test_pesquisa_sem_acentos_e_localizador():
    from biblioteca import navegacao

    assert navegacao.sem_acentos("Boémia — Ai Coração!") == "boemia ai coracao"
    assert navegacao.nomes_sem_acentos("Boémia", "Boémia", "Sonho") == ["boemia"]
    assert navegacao.nomes_sem_acentos("Sonho") == []
    html = navegacao.localizador([{"t": "Fim</script>", "u": "/musicas/fim/", "g": "Música", "p": "fim"}])
    assert 'class="localizador__texto"' in html and "<\\/script>" in html


def test_pagina_de_musica_arrumada():
    from biblioteca import pagina_musica as pm

    md = (
        "# Sonho { .musica-capa__titulo }\n\n"
        '<div class="musica-capa__fim"></div>\n\n'
        "## Cifra {#cifra}\n\n[Em]x\n\n## Por instrumento {#por-instrumento}\n\nz\n\n"
        "## Recursos\n\n\n## Letra\n\n<!-- por escrever -->\n\n## Notas\n\nUma nota.\n"
    )
    out = pm.sem_seccoes_vazias(md)
    assert "## Recursos" not in out and "## Letra" not in out and "## Notas\n\nUma nota." in out
    out = pm.com_atalhos(out)
    assert out.index("musica-capa__fim") < out.index('<nav class="musica-accoes"') < out.index("## Cifra")
    assert pm.atalhos("# T\n\n## Cifra\n") == ""  # um só destino não precisa de acções


def test_accoes_rotulos_e_numero():
    from biblioteca import pagina_musica as pm

    md = "# T\n\n## Cifra\n\n## Partitura interactiva\n\n## Por instrumento\n\n## Onde a tocámos\n"
    out = pm.atalhos(md)
    assert out.startswith('<nav class="musica-accoes" aria-label="Nesta página" data-n="4" data-search-exclude>')
    assert re.findall(r'<a href="#([a-z-]+)" data-accao="([a-z-]+)">', out) == [
        ("cifra", "cifra"), ("tocar", "tocar"), ("por-instrumento", "por-instrumento"), ("onde-a-tocamos", "onde-a-tocamos")]
    assert ">Tocar</a>" in out and ">Tocámos</a>" in out and ">Por instrumento</a>" in out
    assert out.count("<svg") == 4 and out.endswith("</nav>\n")
    seis = md + "\n### Partitura {#partitura}\n\n### Áudio {#audio}\n"
    assert 'data-n="6"' in pm.atalhos(seis) and 'data-n="5"' in pm.atalhos(seis.replace("### Áudio {#audio}", ""))
    assert 'data-n="2"' in pm.atalhos("# T\n\n## Cifra\n\n## Onde a tocámos\n")


def test_letra_em_falta():
    from biblioteca import pagina_musica as pm

    md = "# T\n\n## Cifra\n\nx\n\n## Letra\n\n<!-- por escrever -->\n\n## Notas\n\nUma nota.\n"
    assert not pm.tem_letra(md, tem_cifra=False)
    assert pm.tem_letra(md, tem_cifra=True)  # a letra vem na cifra
    assert pm.tem_letra("# T\n\n## Letra\n\n```\nUma linha\n```\n", tem_cifra=False)
    out = pm.com_letra_em_falta(md, "https://github.com/x/edit/main/docs/musicas/t/index.md")
    letra = out.split("## Letra")[1].split("## Notas")[0]
    assert '<div class="letra-em-falta" data-search-exclude>' in letra
    assert "Ainda não temos a letra desta música" in letra
    assert '<a href="https://github.com/x/edit/main/docs/musicas/t/index.md">Escrever a letra</a>' in letra
    # a secção já não está vazia, por isso fica na página
    assert "## Letra" in pm.sem_seccoes_vazias(out)
    # com letra, ou sem secção «Letra», nada muda
    assert pm.com_letra_em_falta("# T\n\n## Letra\n\nUma linha\n", "u") == "# T\n\n## Letra\n\nUma linha\n"
    assert pm.com_letra_em_falta("# T\n\n## Notas\n", "u") == "# T\n\n## Notas\n"
