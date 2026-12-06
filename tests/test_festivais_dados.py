from pathlib import Path

import yaml

from biblioteca import festivais_dados as fd

PAGINA = """---
festival:
  nome: XVI Ciclone - Festival Internacional de Tunas
  cidade: Angra do Heroísmo, Açores
  datas: 18 a 21 de Abril de 2024
  organizadora: TUSA
  organizadora_url: https://exemplo.pt/tusa
  ensaiador: [Farruko, Benigni]
  premios: [Melhor Tuna, Tuna Mais Tuna (Prémio Mestre Tuso)]
  noites:
    - nome: Noite de Espectáculo (Sábado)
      data: 2024-04-20
      local: Teatro Angrense
      video: abcdefghijk
      alinhamento:
        - {musica: sonho, t: 119}
        - {musica: [nem-as-paredes, adeus], t: 300}
        - {titulo: Odessa Bulgarish, url: https://open.spotify.com/track/x}
---

# XVI Ciclone - Festival Internacional de Tunas (2024)

<figure markdown class="cartaz">
![Icon](x.jpg)
</figure>

## Notas

Texto de alguém.
"""

TITULOS = {"sonho": "Sonho", "nem-as-paredes": "Nem às Paredes Confesso", "adeus": "Adeus é Sempre Adeus"}
CTX = fd.Contexto(raiz="/raiz", titulo_musica=TITULOS.get)


def _docs(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    (docs / "actuacoes/festivais/2024").mkdir(parents=True)
    (docs / "actuacoes/festivais/2023").mkdir(parents=True)
    (docs / "actuacoes/festivais/2024/xvi-ciclone.md").write_text(PAGINA, encoding="utf-8")
    (docs / "actuacoes/festivais/2024/index.md").write_text("# 2024\n", encoding="utf-8")
    (docs / "actuacoes/festivais/2023/xi-padrecos.md").write_text(
        "---\nfestival:\n  nome: XI - Padrecos\n  datas: '2007'\n  participacao: extra-concurso\n"
        "  noites:\n    - {nome: Noite, data: 2023-05-01, alinhamento: [{musica: sonho}, {musica: perdida}]}\n"
        "---\n\n# XI Padrecos (2023)\n",
        encoding="utf-8",
    )
    return docs


def test_ler_e_carregar(tmp_path: Path):
    festivais = fd.carregar(_docs(tmp_path))
    assert [f.slug for f in festivais] == ["xvi-ciclone", "xi-padrecos"]  # mais recente primeiro
    ciclone, padrecos = festivais
    assert ciclone.pagina == "actuacoes/festivais/2024/xvi-ciclone.md"
    assert ciclone.curto == "XVI Ciclone"
    assert padrecos.curto == "XI Padrecos"  # o número sozinho não chega
    assert padrecos.premios is None  # não se sabe
    assert fd.ler_dados("# Sem dados\n") == {}


def test_corpo_do_festival(tmp_path: Path):
    ciclone = fd.carregar(_docs(tmp_path))[0]
    md = fd.corpo_festival(ciclone, CTX)
    assert "<div><dt>Cidade</dt><dd>Angra do Heroísmo, Açores</dd></div>" in md
    assert '<a href="https://exemplo.pt/tusa">TUSA</a>' in md
    assert "<dd>Farruko e Benigni</dd>" in md
    assert "### Noite de Espectáculo (Sábado)" in md
    assert 'id="20042024-noite-de-espectaculo-sabado"' in md
    assert '<div class="video-youtube" data-id="abcdefghijk">' in md
    # minuto do vídeo e ligação para a música
    assert 'href="https://www.youtube.com/watch?v=abcdefghijk&amp;t=119s"' in md
    assert '>▶</span> 1:59</a>' in md
    assert '<a href="/raiz/musicas/sonho/">Sonho</a>' in md
    # medley: as duas músicas
    assert '<a href="/raiz/musicas/nem-as-paredes/">Nem às Paredes Confesso</a> + <a href="/raiz/musicas/adeus/">Adeus é Sempre Adeus</a>' in md
    # sem página: título e ligação própria
    assert 'href="https://open.spotify.com/track/x"' in md and 'Odessa Bulgarish' in md
    assert (
        '<li class="premio-item premio-item--destaque">'
        '<span class="premio premio--destaque">Tuna Mais Tuna (Prémio Mestre Tuso)</span></li>'
    ) in md


def test_destaque_dos_premios():
    assert fd.nivel_premio("Melhor Tuna") == "maior"
    assert fd.nivel_premio("Tuna Mais Tuna (Grande Prémio XXII Lethes)") == "destaque"
    assert fd.nivel_premio("2ª Melhor Tuna") is None
    assert fd.nivel_premio("Melhor Pandeireta") is None
    # Melhor Tuna primeiro, depois Tuna Mais Tuna; os outros pela ordem original
    assert fd.ordenar_premios(
        ["Melhor Pandeireta", "Tuna Mais Tuna", "Melhor Serenata", "Melhor Tuna"]
    ) == ["Melhor Tuna", "Tuna Mais Tuna", "Melhor Pandeireta", "Melhor Serenata"]
    assert fd.premio_html("Melhor Tuna") == '<span class="premio premio--maior">Melhor Tuna</span>'
    assert fd.premio_html("Melhor <Solista>") == "Melhor &lt;Solista&gt;"


def test_premios_omissos_vazios_e_extra_concurso(tmp_path: Path):
    padrecos = fd.carregar(_docs(tmp_path))[1]
    assert "Participação extra-concurso." in fd.corpo_festival(padrecos, CTX)
    padrecos.dados.pop("participacao")
    assert "## Prémios" not in fd.corpo_festival(padrecos, CTX)  # não se sabe
    padrecos.dados["premios"] = []
    assert "Nenhum prémio." in fd.corpo_festival(padrecos, CTX)


def test_inserir_a_seguir_ao_cartaz():
    md = "# T\n\n<figure markdown class=\"cartaz\">\n![x](y)\n</figure>\n\n## Notas\n"
    out = fd.inserir(md, "BLOCO")
    assert out.index("</figure>") < out.index("BLOCO") < out.index("## Notas")
    assert fd.inserir("# T\n\n## Notas\n", "BLOCO").index("BLOCO") < fd.inserir("# T\n\n## Notas\n", "BLOCO").index("## Notas")


def test_palmares_tabela_e_onde_tocamos(tmp_path: Path):
    festivais = fd.carregar(_docs(tmp_path))
    pal = fd.palmares(festivais, CTX, ["Melhor Tuna", "Tuna Mais Tuna"])
    assert pal.index("Melhor Tuna") < pal.index("Tuna Mais Tuna")
    # os dois prémios principais em cartões; o pormenor entre parênteses conta no prémio
    assert (
        '<section class="palmares-cartao palmares-cartao--destaque"><header class="palmares-cartao__topo">'
        '<span class="premio premio--destaque">Tuna Mais Tuna</span>'
        '<span class="palmares-vezes"><strong>1</strong> vez</span></header>'
    ) in pal
    assert '<ul class="palmares-anos"><li><a href="/raiz/actuacoes/festivais/2024/xvi-ciclone/"' in pal
    # o ano e o nome curto do festival à vista (o "title" não se vê no telemóvel)
    assert '<span class="palmares-anos__ano">2024</span> <span class="palmares-anos__nome">XVI Ciclone</span>' in pal
    assert "<table" not in pal.split("## Por ano")[0]
    assert "**2024**" in pal and '<details class="recolhida" markdown open>' in pal
    assert "<strong>2</strong> prémios" in pal
    tab = fd.tabela(festivais, CTX)
    assert tab.count('<li class="lista-festivais__item" data-procura') == 2
    assert "<table" not in tab
    # os prémios em pastilhas; Tuna Mais Tuna com o selo de destaque
    assert '<li><span class="premio premio--destaque">Tuna Mais Tuna (Prémio Mestre Tuso)</span></li>' in tab
    assert 'data-procura="2024 xvi ciclone' in tab
    assert "Extra-concurso" in tab
    onde = fd.onde_tocamos("sonho", festivais, CTX)
    assert onde.startswith("## Onde a tocámos")
    assert "2024 · [XVI Ciclone](/raiz/actuacoes/festivais/2024/xvi-ciclone/)" in onde
    assert "[vídeo em 1:59](https://www.youtube.com/watch?v=abcdefghijk&t=119s)" in onde
    assert "2023 · [XI Padrecos]" in onde
    # sempre recolhida, mesmo com poucas actuações
    assert '<details class="recolhida" markdown><summary>2 actuações</summary>' in onde
    assert fd.onde_tocamos("nada", festivais, CTX) == ""


def test_anos_em_palco_um_por_actuacao(tmp_path: Path):
    festivais = fd.carregar(_docs(tmp_path))  # «sonho» no Ciclone de 2024 e nos Padrecos de 2023
    assert fd.anos_em_palco("sonho", festivais) == [2024, 2023]
    assert fd.anos_em_palco("adeus", festivais) == [2024]  # item com duas músicas seguidas
    assert fd.anos_em_palco("nada", festivais) == []


def test_avisos(tmp_path: Path):
    festivais = fd.carregar(_docs(tmp_path))
    av = fd.avisos(festivais, {"sonho", "nem-as-paredes", "adeus"}, {"Melhor Tuna", "Tuna Mais Tuna"})
    assert av == [
        "actuacoes/festivais/2023/xi-padrecos.md: datas '2007' não são de 2023",
        "actuacoes/festivais/2023/xi-padrecos.md: música 'perdida' não está no catálogo",
    ]


def test_festivais_do_repositorio():
    """Todas as páginas têm dados, e músicas e prémios batem certo com o catálogo."""
    docs = Path("docs")
    festivais = fd.carregar(docs)
    assert len(festivais) >= 211
    musicas = {p.stem for p in Path("catalogo/musicas").glob("*.yaml")}
    premios = set(yaml.safe_load(Path("catalogo/premios.yaml").read_text(encoding="utf-8")))
    av = fd.avisos(festivais, musicas, premios)
    assert not [a for a in av if "sem bloco" in a or "catálogo" in a or "premios.yaml" in a], av


def test_montra_da_pagina_inicial():
    from biblioteca import inicio

    ctx = fd.Contexto(raiz="/raiz", titulo_musica=lambda s: None)
    f1 = fd.Festival(ano="2024", slug="a", pagina="actuacoes/festivais/2024/a.md", dados={"nome": "XVI Ciclone", "premios": ["Melhor Tuna", "Tuna Mais Tuna"]})
    f2 = fd.Festival(ano="1990", slug="b", pagina="actuacoes/festivais/1990/b.md", dados={"nome": "IV FITU"})
    html = inicio.montra({"original": 10, "versao": 3, "": 5}, [f1, f2], ctx, lambda f: "/raiz/c.jpg" if f is f1 else None)
    assert '<span class="montra__numero">18</span>' in html and "<strong>10</strong> originais" in html
    assert "por classificar" not in html.lower()  # o que falta classificar não é montra
    assert '<span class="montra__numero">2</span>' in html and "de 1990 a 2024" in html
    assert html.count("<img") == 1 and 'alt="Cartaz: XVI Ciclone (2024)"' in html
    assert "<strong>2</strong> prémios no palmarés" in html


def test_por_confirmar_vai_para_o_log_e_nao_para_a_pagina():
    """O que falta confirmar fica no bloco festival: e sai na lista do build."""
    f = fd.Festival(
        ano="2026", slug="x", pagina="actuacoes/festivais/2026/x.md",
        dados={"nome": "X", "datas": "7 de Novembro de 2026", "premios": [],
               "por_confirmar": ["O cartaz não tem o ano.", "O prémio pode ser outro."]},
    )
    av = fd.avisos([f], set(), set())
    assert av == [
        "actuacoes/festivais/2026/x.md: por confirmar: O cartaz não tem o ano.",
        "actuacoes/festivais/2026/x.md: por confirmar: O prémio pode ser outro.",
    ]
    f.dados["por_confirmar"] = "Uma frase só."
    assert fd.avisos([f], set(), set()) == ["actuacoes/festivais/2026/x.md: por confirmar: Uma frase só."]


def test_paginas_de_festival_sem_notas_de_manutencao():
    """Notas para quem mantém ("confirma-o…") vão em por_confirmar:, não na página."""
    vistas = [
        str(p) for p in Path("docs/actuacoes/festivais").rglob("*.md")
        if "confirma-o" in p.read_text(encoding="utf-8")
    ]
    assert not vistas, vistas


def test_categorias_cobrem_catalogo_sem_duplicados():
    import yaml
    raiz = Path(__file__).resolve().parents[1]
    categorias = yaml.safe_load((raiz / 'catalogo/categorias-premios.yaml').read_text())
    premios = yaml.safe_load((raiz / 'catalogo/premios.yaml').read_text())
    nomes = [nome for grupo in categorias.values() for nome in grupo]
    assert len(nomes) == len(set(nomes))
    assert set(nomes) == set(premios)


def test_palmares_agrupa_sem_perder_premios_nem_classificacoes():
    f = fd.Festival(ano='2024', slug='x', pagina='actuacoes/festivais/2024/x.md', dados={
        'nome': 'Festival X', 'premios': ['Melhor Bandeira', 'Melhor Porta-Estandarte (Prémio especial)', '2ª Melhor Pandeireta']})
    mapping = {'Melhor Bandeira': 'Bandeira / Estandarte', 'Melhor Porta-Estandarte': 'Bandeira / Estandarte',
               '2ª Melhor Pandeireta': 'Pandeireta'}
    html = fd.palmares([f], CTX, ['Bandeira / Estandarte', 'Pandeireta'], mapping)
    categorias = html.split('## Por ano')[0]
    assert categorias.count('class="palmares-linha"') == 2
    assert '<strong>3</strong> prémios' in categorias
    assert '<strong>1</strong> festivais premiados' in categorias
    assert '<strong>2</strong> vezes' in categorias
    assert 'Melhor Porta-Estandarte (Prémio especial)</small>' in categorias
    assert '2ª Melhor Pandeireta</small>' in categorias


def test_lethes_2024_conta_apenas_como_tuna_mais_tuna():
    docs = Path(__file__).resolve().parents[1] / 'docs'
    f = next(f for f in fd.carregar(docs) if f.ano == '2024' and f.slug == 'xxii-lethes')
    html = fd.palmares([f], CTX, ['Melhor Tuna', 'Tuna Mais Tuna'])
    categorias = html.split('## Por ano')[0]
    assert len(f.premios) == 1
    assert '<strong>1</strong> prémios' in categorias
    assert 'palmares-cartao--maior' not in categorias
    assert 'palmares-cartao--destaque' in categorias
    assert categorias.count('Tuna Mais Tuna (Grande Prémio XXII Lethes)') == 1


def test_pagina_festival_preserva_cartaz_notas_e_ordem(tmp_path: Path):
    f = fd.carregar(_docs(tmp_path))[0]
    cartaz = '<figure markdown class="cartaz">\n![Cartaz](cartaz.jpg){width=500}\n</figure>'
    original = '# Título antigo\n\n' + cartaz + '\n\n## Notas\n\nTexto livre e [ligação](https://exemplo.pt).\n'
    md = fd.montar_pagina(original, f, CTX)
    assert md.count(cartaz) == 1
    assert '# Título antigo' not in md
    assert md.count('# XVI Ciclone\n') == 1
    assert md.index('## Prémios') < md.index('## Espectáculo') < md.index('## Notas')
    assert 'Texto livre e [ligação](https://exemplo.pt).' in md
    assert '#### Vídeo da Actuação' not in md
    assert '#### Alinhamento da Actuação' not in md
    assert 'data-id="abcdefghijk"' in md
    assert 'watch?v=abcdefghijk&amp;t=119s' in md


def test_pagina_festival_sem_cartaz_noites_ou_premios():
    f = fd.Festival('1990', 'x', 'x.md', {'nome': 'Festival X', 'cidade': 'Braga'})
    md = fd.montar_pagina('# Festival X\n\n## Notas\n\nMemória da edição.', f, CTX)
    assert '# Festival X' in md and 'Memória da edição.' in md
    assert 'festival-cabecalho__cartaz' not in md
    assert '## Espectáculo' not in md
    assert '## Prémios' not in md
    assert 'Ver actuações' not in md
    assert 'Braga' in md


def test_faixa_separa_musica_e_gravacao_e_escapa_texto():
    item = {'musica': 'sonho', 't': 0, 'nota': '<ensaio>'}
    html = fd._faixa_alinhamento(item, {'video': 'abcdefghijk'}, CTX)
    assert 'href="/raiz/musicas/sonho/"' in html
    assert 'href="https://www.youtube.com/watch?v=abcdefghijk"' in html
    assert 'Ouvir Sonho (0:00)' in html
    assert '&lt;ensaio&gt;' in html
    assert '<ensaio>' not in html
    assert 'festival-faixa__ouvir' not in fd._faixa_alinhamento({'titulo': 'Homenagem'}, {}, CTX)


def test_participacao_online_independente_e_premios_desconhecidos():
    docs = Path(__file__).resolve().parents[1] / 'docs'
    fs = fd.carregar(docs)
    assert all(f.participacao in {'a-concurso', 'extra-concurso'} for f in fs)
    virtual = next(f for f in fs if f.slug == 'i-la-tuna-sigue')
    assert virtual.participacao == 'extra-concurso'
    assert virtual.dados['formato'] == 'online'
    html = fd.corpo_festival(virtual, CTX)
    assert '<dt>Formato</dt><dd>Online</dd>' in html
    assert '<dt>Participação</dt><dd>Extra-concurso</dd>' in html
    normal = fd.Festival('2024', 'normal', 'normal.md', {'nome': 'Normal'})
    html = fd.corpo_festival(normal, CTX)
    assert '<dt>Participação</dt>' not in html
    assert 'Nenhum prémio.' not in html
