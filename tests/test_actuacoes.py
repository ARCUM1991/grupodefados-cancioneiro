import json
from pathlib import Path
from bs4 import BeautifulSoup
from biblioteca import actuacoes, catalogo


def test_all_source_albums_have_pages_and_local_photos():
    events=actuacoes.carregar()
    sources=json.loads(Path('fontes/actuacoes-inventario.json').read_text())
    albums = [e for e in events if e['origem']]
    assert {e['origem'] for e in albums} == {e['url'] for e in sources}
    assert len(albums)==33
    assert len([e for e in albums if e['data']])==32
    assert len({e['slug'] for e in events}) == len(events)
    for e in events:
        assert (Path('docs')/actuacoes.url(e,'').strip('/')/'index.md').exists()
        for f in e['fotos']:
            assert (Path('docs')/actuacoes.imagem(f,'').lstrip('/')).read_bytes().startswith(b'\xff\xd8')


def test_index_and_gallery_preserve_sources_and_empty_albums():
    html=BeautifulSoup(actuacoes.indice('/preview'),'html.parser')
    assert len(html.select('li[data-procura]'))==len(actuacoes.carregar())
    assert all(a['href'].startswith('/preview/actuacoes/') for a in html.select('.cartazes a'))
    musicas = catalogo.carregar('catalogo').musicas
    for e in actuacoes.carregar():
        page=actuacoes.pagina(e['slug'],'/preview', musicas)
        assert page.count('<figure>')==len(e['fotos'])
        if not e['origem']:
            assert 'Drive' not in page
            assert '## Repertório' in page
            continue
        assert e['origem'] in page
        if not e['fotos']: assert 'ainda não contém fotografias' in page


def test_reitoria_setlist_links_to_songs_in_performance_order():
    slug = '2027-01-08-reitoria-da-universidade-do-minho'
    html = BeautifulSoup(actuacoes.indice('/preview'), 'html.parser')
    card = html.select_one(f'#ano-2027 a[href="/preview/actuacoes/2027/{slug}/"]')
    assert '08/01/2027' in card.text and 'Reitoria da Universidade do Minho' in card.text
    page = actuacoes.pagina(slug, '/preview', catalogo.carregar('catalogo').musicas)
    assert [line for line in page.splitlines() if '/musicas/' in line] == [
        '1. [Bailados do Minho](/preview/musicas/bailados-do-minho/)',
        '2. [Lá Longe](/preview/musicas/la-longe/)',
        '3. [Samaritana](/preview/musicas/samaritana/)',
        '4. [Toada Beirã](/preview/musicas/toada-beira/)',
        '5. [Fado da Noite](/preview/musicas/fado-da-noite/)',
        '6. [O Meu Desejo](/preview/musicas/o-meu-desejo/) *(opcional)*',
        '7. [À Porta do Minho](/preview/musicas/a-porta-do-minho/)',
    ]
