import json
from pathlib import Path
from bs4 import BeautifulSoup
from biblioteca import actuacoes


def test_all_source_albums_have_pages_and_local_photos():
    events=actuacoes.carregar()
    sources=json.loads(Path('fontes/actuacoes-inventario.json').read_text())
    assert {e['origem'] for e in events} == {e['url'] for e in sources}
    assert len(events)==33
    assert len([e for e in events if e['data']])==32
    for e in events:
        assert (Path('docs')/actuacoes.url(e,'').strip('/')/'index.md').exists()
        for f in e['fotos']:
            assert (Path('docs')/actuacoes.imagem(f,'').lstrip('/')).read_bytes().startswith(b'\xff\xd8')


def test_index_and_gallery_preserve_sources_and_empty_albums():
    html=BeautifulSoup(actuacoes.indice('/preview'),'html.parser')
    assert len(html.select('li[data-procura]'))==33
    assert all(a['href'].startswith('/preview/actuacoes/') for a in html.select('.cartazes a'))
    for e in actuacoes.carregar():
        page=actuacoes.pagina(e['slug'],'/preview')
        assert e['origem'] in page
        assert page.count('<figure>')==len(e['fotos'])
        if not e['fotos']: assert 'ainda não contém fotografias' in page
