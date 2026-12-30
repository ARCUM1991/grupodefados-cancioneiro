"""Integration checks for the imported Grupo de Fados archive."""
import json
from pathlib import Path
from biblioteca import catalogo, render, urls


def test_catalogue_and_all_references_are_resolvable():
    cat = catalogo.carregar('catalogo')
    assert catalogo.validar(cat) == []
    assert len(cat.musicas) == 54
    external = cat.config['drive_ficheiros']
    for m in cat.musicas.values():
        assert (Path('docs') / m.pagina).is_file()
    all_files = [f for m in cat.musicas.values() for f in m.ficheiros]
    all_files += [f for c in cat.colecoes.values() for f in c.ficheiros]
    assert {f.caminho for f in all_files if not f.origem} == {'musicas/fado-da-noite/fado-da-noite-cifra.pdf'}
    for f in all_files:
        assert f.caminho in external or (Path('docs/material') / f.caminho).is_file(), f.caminho
        if f.extensao == 'pdf':
            assert (Path('docs/material') / f.caminho).read_bytes().startswith(b'%PDF')
    assert set(external) <= {f.caminho for f in all_files}


def test_every_source_file_is_accounted_for():
    imported = set(json.loads(Path('fontes/importacao.json').read_text())['ids_importados'])
    sources = []
    for name in ['drive', 'ensaios', 'recursos']:
        sources += json.loads(Path(f'fontes/{name}-inventario.json').read_text())
    assert {f['id'] for f in sources} == imported
    cat = catalogo.carregar('catalogo')
    origins = '\n'.join(f.origem or '' for m in [*cat.musicas.values(), *cat.colecoes.values()] for f in m.ficheiros)
    origins += Path('docs/sobre.md').read_text()
    assert all(f['id'] in origins for f in sources)


def test_source_pages_and_known_variants_are_preserved():
    pages = json.loads(Path('fontes/paginas-cancioneiro.json').read_text())
    assert {p['pagina_pdf'] for p in pages} == set(range(3, 32))
    assert len({p['slug'] for p in pages}) == 29
    cat = catalogo.carregar('catalogo')
    assert len(cat.musicas['vejam-bem'].ficheiros) == 2
    assert cat.musicas['fado-hilario'].ficha != cat.musicas['fado-hilario-manuel-alegre'].ficha
    assert {'cancao', 'cancao-das-lagrimas', 'cancao-de-embalar'} <= set(cat.musicas)


def test_drive_guides_use_lazy_previews_and_fallback_links():
    cat = catalogo.carregar('catalogo')
    m = cat.musicas['a-meia-noite-ao-luar']
    guide = next(f for f in m.ficheiros if f.tipo == 'audio')
    html = render._item(cat, guide)
    assert 'data-drive-src="https://drive.google.com/file/d/' in html
    assert 'Abrir na Drive' in html
    assert '<audio' not in html
    assert urls.url_ficheiro(cat.config, guide.caminho).endswith('/view')


def test_repertoire_is_consolidated_by_album_membership():
    from biblioteca import fados_visual, discografia
    from bs4 import BeautifulSoup
    cat = catalogo.carregar('catalogo')
    album = discografia.carregar(Path('catalogo/discografia.yaml'))[0]
    assert len(album.faixas) == len({f.slug for f in album.faixas}) == 12
    assert all(f.slug in cat.musicas for f in album.faixas)
    html = BeautifulSoup(fados_visual.indice(cat, ''), 'html.parser')
    view = html.select_one('.lista-musicas__vista[data-ordem="az"]')
    assert len(view.select('[data-tipo="cd"]')) == 12
    assert len(view.select('[data-tipo="fora-cd"]')) == 42
    assert len({a['href'] for a in view.select('a.lista-musicas__quadrado')}) == 54
    assert 'Cancioneiro 2026' not in html.get_text()


def test_titulos_do_cd_na_capa_e_nas_duas_ordenacoes_sem_duplicar_fichas():
    from types import SimpleNamespace
    from bs4 import BeautifulSoup
    from biblioteca import discografia, navegacao
    from main import define_env

    macros = {}
    env = SimpleNamespace(conf={"site_url": "https://exemplo.pt/grupo/"},
                          macro=lambda fn: macros.setdefault(fn.__name__, fn))
    define_env(env)
    capa = BeautifulSoup(macros["localizador"](), "html.parser")
    entradas = json.loads(capa.select_one(".localizador__dados").string)
    indice = BeautifulSoup(macros["indice_fados"](), "html.parser")
    vistas = indice.select(".lista-musicas__vista")
    assert len(vistas) == 2
    for faixa in discografia.carregar(Path("catalogo/discografia.yaml"))[0].faixas:
        destino = f"/grupo/musicas/{faixa.slug}/"
        nome = navegacao.sem_acentos(faixa.titulo)
        resultados = [e for e in entradas if e["u"] == destino]
        assert len(resultados) == 1 and nome in resultados[0]["p"]
        for vista in vistas:
            cartoes = vista.select(f'a.lista-musicas__quadrado[href="{destino}"]')
            assert len(cartoes) == 1 and nome in cartoes[0]["data-procura"]
            assert cartoes[0].select_one(".lista-musicas__nome").text == resultados[0]["t"]


def test_discografia_do_grupo_mostra_apenas_dados_das_faixas_presentes():
    from bs4 import BeautifulSoup
    from biblioteca import discografia

    albuns = discografia.carregar(Path("catalogo/discografia.yaml"))
    html = BeautifulSoup(discografia.pagina(albuns), "html.parser")
    assert html.select_one(".disco__legenda").text == "À direita, a duração."
    assert not html.select(".disco__cor")
    assert len(html.select("a.disco__linha .disco__duracao")) == 12
    assert "1992–1992" not in html.text


def test_tecnica_corrige_a_apresentacao_preservando_as_fontes():
    from bs4 import BeautifulSoup

    cat = catalogo.carregar()
    originais = [f for f in cat.colecoes["tecnica"].ficheiros if f.titulo.startswith("Técnica/")]
    html = BeautifulSoup(render.colecao(cat, "tecnica"), "html.parser")
    videos = [v for v in html.select(".ficheiro--drive") if "Posição da mão direita" in v.summary.text]
    assert len(videos) == len(originais) == 16
    for video, fonte in zip(videos, originais):
        assert video.summary.text == video.iframe["title"]
        assert not set("¢‚ข") & set(video.summary.text)
        assert cat.config["drive_ficheiros"][fonte.caminho] in video.iframe["data-drive-src"]
    assert "António Brojo" in html.text and "Marcha em Fá" in html.text
    assert "Ré Menor Artur Paredes III" in html.text
    assert any("Ant¢nio" in f.titulo for f in originais)


def test_music_filters_distinguish_instrumentals_from_missing_lyrics():
    from biblioteca import fados_visual, navegacao
    from bs4 import BeautifulSoup
    cat = catalogo.carregar('catalogo')
    html = BeautifulSoup(fados_visual.indice(cat, ''), 'html.parser')
    assert [b.get_text(" ", strip=True) for b in html.select('.lista-musicas__tipos button')] == [
        'Todas 54', 'CD: Serenata 12', 'Instrumental 12', 'Fado 42']
    assert [b.text for b in html.select('.lista-musicas__ordens button')] == ['A–Z', 'Tom']
    assert len(html.select('.lista-musicas__vista')) == 2
    cards = html.select('.lista-musicas__vista[data-ordem="az"] .lista-musicas__quadrado')
    titles = [a.select_one('.lista-musicas__nome').text for a in cards]
    assert titles == sorted(titles, key=navegacao.sem_acentos)
    assert html.select_one('a[href="/musicas/bailados-do-minho/"]')['data-genero'] == 'instrumental'
    assert html.select_one('a[href="/musicas/bailados-do-minho/"]')['data-tipo'] == 'cd'
    assert html.select_one('a[href="/musicas/coimbra-mae-e-madastra/"]')['data-genero'] == 'fado'


def test_music_key_sort_uses_catalogue_key_before_intro_chord():
    from biblioteca import fados_visual
    from bs4 import BeautifulSoup
    html = BeautifulSoup(fados_visual.indice(catalogo.carregar('catalogo'), ''), 'html.parser')
    view = html.select_one('.lista-musicas__vista[data-ordem="tom"]')
    assert len(view.select('.lista-musicas__quadrado')) == 54
    asas = view.select_one('a[href="/musicas/asas-brancas/"]')
    assert asas.find_parent('section').h2.get_text().startswith('Em Dm ')
    assert 'Tom: Dm' in asas.get_text()
    unknown = view.select('.lista-musicas__seccao')[-1]
    assert unknown.h2.get_text().startswith('Sem tom indicado')
    assert unknown.select_one('a[href="/musicas/bailados-do-minho/"]')

def test_music_cards_show_key_duration_and_composer_instead_of_materials():
    from biblioteca import fados_visual
    from bs4 import BeautifulSoup
    html = BeautifulSoup(fados_visual.indice(catalogo.carregar('catalogo'), ''), 'html.parser')
    card = html.select_one('a[href="/musicas/a-meia-noite-ao-luar/"] .lista-musicas__meta')
    assert card.text == '3:45 · Música: Popular'
    asas = html.select_one('a[href="/musicas/asas-brancas/"] .lista-musicas__meta')
    assert asas.text == 'Música: Afonso de Sousa'
    assert not any(word in html.select_one('.lista-musicas__vista').text for word in [
        'PDF', 'guia', 'partitura interactiva', 'letra e acordes'])


def test_album_watermark_only_appears_on_album_tracks_in_both_views():
    from biblioteca import fados_visual
    from bs4 import BeautifulSoup
    html = BeautifulSoup(fados_visual.indice(catalogo.carregar('catalogo'), '/preview'), 'html.parser')
    for view in html.select('.lista-musicas__vista'):
        assert len(view.select('.lista-musicas__marca-agua')) == 12
        for card in view.select('.lista-musicas__quadrado'):
            cover = card.select_one('.lista-musicas__marca-agua')
            if card['data-tipo'] == 'cd':
                assert cover['src'] == '/preview/_assets/images/discografia/serenata-1992.jpg'
                assert cover['alt'] == ''
                assert card.select_one('.lista-musicas__tipo').text == 'CD: Serenata'
            else:
                assert cover is None
                assert card.select_one('.lista-musicas__tipo') is None
    assert 'Fora do CD' not in html.text


def test_music_material_filters_and_visible_key_origins_match_catalogue():
    from collections import Counter
    from bs4 import BeautifulSoup
    from biblioteca import fados_visual

    cat = catalogo.carregar("catalogo")
    html = BeautifulSoup(fados_visual.indice(cat, "/ensaio"), "html.parser")
    for vista in html.select(".lista-musicas__vista"):
        cartoes = vista.select(".lista-musicas__quadrado")
        assert Counter(f for c in cartoes for f in c["data-formatos"].split()) == {
            "pdf": 36, "partitura": 18, "cd": 12, "cifra": 34,
        }
        assert Counter(i for c in cartoes for i in c["data-instrumentos"].split()) == {
            "guitarra-portuguesa": 17, "guitarras": 11,
        }
        assert len(vista.select(".lista-musicas__origem")) == 34
        for cartao in cartoes:
            slug = cartao["href"].split("/")[-2]
            origem = cartao.select_one(".lista-musicas__origem")
            if cat.musicas[slug].ficha.get("tonalidade"):
                assert origem.text.startswith("Tom: ")
            elif "cifra" in cartao["data-formatos"].split():
                assert origem.text.startswith("Tom estimado: ")
            else:
                assert origem is None


def test_instrument_index_links_each_panel_and_interactive_score_once():
    from bs4 import BeautifulSoup
    from biblioteca import fados_visual

    cat = catalogo.carregar("catalogo")
    ctx = render.Contexto("/ensaio", {m.pagina for m in cat.musicas.values()})
    html = BeautifulSoup(render.por_instrumento(cat, ctx), "html.parser")
    paineis = [a["href"] for a in html.select(".instrumento a")]
    assert len(paineis) == len(set(paineis)) == 28
    for href in paineis:
        pagina, ancora = href.split("#")
        assert pagina.startswith("/ensaio/musicas/")
        assert f'id="{ancora}"' in render.material_por_instrumento(cat, pagina.split("/")[-2])
    partituras = [a["href"] for a in html.select(".indice-partituras a")]
    assert len(partituras) == 18
    assert set(partituras) == {
        f"/ensaio/musicas/{m.slug}/partitura/" for m in cat.musicas.values() if m.partitura_interactiva
    }
    assert 'href="/ensaio/instrumentos/#partituras"' in fados_visual.montra(cat, "/ensaio")
    assert "Drive" in html.get_text() and "PDF" in html.get_text() and "Guitar Pro" in html.get_text()
