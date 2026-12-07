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


def test_todos_os_festivais_por_ano():
    from biblioteca import festivais_dados
    from html.parser import HTMLParser

    class Pagina(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids, self.ligacoes, self.procuras = [], [], []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if 'id' in attrs:
                self.ids.append(attrs['id'])
            if tag == 'a':
                self.ligacoes.append(attrs['href'])
            if 'data-procura' in attrs:
                self.procuras.append(attrs['data-procura'])

    docs = Path(__file__).resolve().parents[1] / 'docs'
    dados = festivais_dados.carregar(docs)
    pagina = Pagina()
    pagina.feed(festivais.por_ano(dados, docs, '/manual'))
    assert pagina.ids == [f'ano-{ano}' for ano in sorted({f.ano for f in dados}, reverse=True)]
    assert len(pagina.procuras) == len(dados)
    assert [u for u in pagina.ligacoes if u.startswith('#')] == [f'#{i}' for i in pagina.ids]
    for f in dados:
        assert pagina.ligacoes.count(f'/manual/{festivais.url_de(f.pagina)}') == 1


def test_meses_dos_festivais():
    from biblioteca.festivais_dados import Festival
    f = Festival('2024', 'x', 'x.md', {'datas': '31 de Maio a 2 de Junho de 2024'})
    assert festivais.meses_do_festival(f) == 'Maio–Junho'
    f.dados = {'noites': [{'data': '2024-04-18'}, {'data': '2024-04-19'}]}
    assert festivais.meses_do_festival(f) == 'Abril'
    f.dados = {'noites': [{'data': '2023-04-18'}]}
    assert festivais.meses_do_festival(f) == ''
    f.dados = {}
    assert festivais.meses_do_festival(f) == ''


def test_data_da_edicao_e_ordenacao():
    from biblioteca.festivais_dados import Festival
    f = Festival('2024', 'x', 'x.md', {'datas': '31 de Maio a 2 de Junho de 2024',
                                     'noites': [{'data': '2023-12-01'}]})
    assert festivais.data_do_festival(f) == '2024-05-31'
    f.dados = {'datas': '8 a 9 de Novembro de 2024'}
    assert festivais.data_do_festival(f) == '2024-11-08'
    f.dados = {'datas': 'Abril de 2024'}
    assert festivais.data_do_festival(f) == '2024-04-01'
    f.dados = {'datas': '2007', 'noites': [{'data': '2007-12-01'}]}
    assert festivais.data_do_festival(f) == ''
    cedo = Festival('2024', 'cedo', 'cedo.md', {'nome': 'Festival cedo', 'datas': '1 de Março de 2024'})
    tarde = Festival('2024', 'tarde', 'tarde.md', {'nome': 'Festival tarde', 'datas': '1 de Novembro de 2024'})
    html = festivais.por_ano([f, cedo, tarde], Path('/tmp'), '')
    assert html.index('href="/tarde/') < html.index('href="/cedo/') < html.index('href="/x/')


def test_bordas_dos_premios_e_excepcao_visual_lethes():
    from biblioteca.festivais_dados import Festival, carregar
    f = Festival('2024', 'x', 'x.md', {'premios': ['2ª Melhor Tuna']})
    assert festivais.destaques_do_festival(f) == ()
    f.dados['premios'] = ['Melhor Tuna', 'Tuna Mais Tuna (Prémio especial)']
    assert festivais.destaques_do_festival(f) == ('maior', 'destaque')
    docs = Path(__file__).resolve().parents[1] / 'docs'
    lethes = Festival('2024', 'xxii-lethes', 'lethes.md', {'premios': ['Tuna Mais Tuna (Grande Prémio XXII Lethes)'], 'destaques_cartaz': ['Melhor Tuna', 'Tuna Mais Tuna']})
    assert festivais.destaques_do_festival(lethes) == ('maior', 'destaque')
    assert lethes.premios == ['Tuna Mais Tuna (Grande Prémio XXII Lethes)']
    html = festivais.por_ano([lethes], docs, '')
    assert 'cartazes__capa--maior cartazes__capa--destaque' in html


def test_extra_concurso_marcado_e_escondido_por_omissao():
    from biblioteca.festivais_dados import Festival
    normal = Festival('2024', 'normal', 'normal.md', {'nome': 'Normal'})
    extra = Festival('2023', 'extra', 'extra.md', {'nome': 'Convidados', 'participacao': 'extra-concurso'})
    html = festivais.por_ano([normal, extra], Path('/tmp'), '')
    assert 'data-participacao="a-concurso" aria-pressed="true"' in html
    assert 'data-participacao="extra-concurso" hidden' in html
    assert 'id="ano-2023" hidden' in html
    assert 'class="cartazes__detalhe">Extra-concurso</span>' in html
    assert 'class="cartazes__detalhe">A concurso</span>' not in html


def test_navegacao_festivais_cartazes_ordem_e_extremos(tmp_path):
    from biblioteca.festivais_dados import Festival
    docs = _docs(tmp_path)
    antigo = Festival('2024', 'xvi-ciclone', 'actuacoes/festivais/2024/xvi-ciclone.md', {'nome': 'Ciclone', 'datas': '18 de Abril de 2024'})
    atual = Festival('2024', 'atual', 'actuacoes/festivais/2024/atual.md', {'nome': 'Atual', 'datas': '1 de Maio de 2024'})
    novo = Festival('2025', 'novo', 'actuacoes/festivais/2025/novo.md', {'nome': 'Novo'})
    fs = [novo, antigo, atual]
    html = festivais.navegacao_festivais(atual, fs, docs, '/manual')
    assert 'href="/manual/actuacoes/festivais/2024/xvi-ciclone/"' in html
    assert 'src="/manual/_assets/images/posters/miniaturas/2024/xvi-ciclone.jpg"' in html
    assert 'href="/manual/actuacoes/festivais/2025/novo/"' in html
    assert 'festival-vizinhos__sem' in html
    assert 'festival-vizinhos__anterior' not in festivais.navegacao_festivais(antigo, fs, docs, '')
    assert 'festival-vizinhos__seguinte' not in festivais.navegacao_festivais(novo, fs, docs, '')
    assert festivais.navegacao_festivais(atual, [atual], docs, '') == ''
