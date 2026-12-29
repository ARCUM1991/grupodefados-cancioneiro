import json
from datetime import date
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
    assert 'Concerto de 35 anos da ARCUM' in card.text
    assert 'reitoria' in card.parent['data-procura']
    page = actuacoes.pagina(slug, '/preview', catalogo.carregar('catalogo').musicas)
    assert '# Concerto de 35 anos da ARCUM' in page
    assert 'Reitoria da Universidade do Minho' in page
    songs = [
        ('Bailados do Minho', 'bailados-do-minho'),
        ('Lá Longe', 'la-longe'),
        ('Samaritana', 'samaritana'),
        ('Toada Beirã', 'toada-beira'),
        ('Fado da Noite', 'fado-da-noite'),
        ('O Meu Desejo', 'o-meu-desejo'),
        ('À Porta do Minho', 'a-porta-do-minho'),
    ]
    links = [f'/preview/musicas/{song}/?actuacao={slug}&ordem={i}'
             for i, (_, song) in enumerate(songs, 1)]
    assert [line for line in page.splitlines() if '/musicas/' in line] == [
        f'{i + 1}. [{title}]({links[i]})' + (' *(opcional)*' if i == 5 else '')
        for i, (title, _) in enumerate(songs)
    ]
    musicas = catalogo.carregar('catalogo').musicas
    for i, (_, song) in enumerate(songs):
        html = BeautifulSoup(actuacoes.navegacao_repertorio(song, '/preview', musicas), 'html.parser')
        nav = html.select_one(f'template[data-actuacao="{slug}"][data-ordem="{i + 1}"]').nav
        assert nav.select_one('.ordem-actuacao__lista')['href'] == card['href'] + '#repertorio'
        assert nav.b.string == f'{i + 1} de 7' + (' (opcional)' if i == 5 else '')
        assert [a['href'] for a in nav.select('[rel="prev"]')] == ([links[i-1]] if i else [])
        assert [a['href'] for a in nav.select('[rel="next"]')] == links[i+1:i+2]


def test_setlist_navigation_keeps_repeat_performances_separate(monkeypatch):
    entries = [{'slug': name} for name in ['la-longe', 'samaritana', 'la-longe']]
    event = dict(slug='ensaio', ano='2027', titulo='Ensaio', repertorio=entries)
    monkeypatch.setattr(actuacoes, 'alinhamentos', lambda: [event])
    musicas = catalogo.carregar('catalogo').musicas
    html = BeautifulSoup(actuacoes.navegacao_repertorio('la-longe', '', musicas), 'html.parser')
    assert [t['data-ordem'] for t in html.select('template')] == ['1', '3']
    first, last = html.find_all('nav')
    assert first.select_one('[rel="prev"]') is None
    assert last.select_one('[rel="next"]') is None
    assert first.select_one('[rel="next"]')['href'] == last.select_one('[rel="prev"]')['href']
    assert actuacoes.navegacao_repertorio('fado-da-noite', '', musicas) == ''


def test_homepage_links_to_the_concert_until_the_end_of_the_day():
    for day in (date(2026, 12, 29), date(2027, 1, 8)):
        html = BeautifulSoup(actuacoes.proxima('/preview', day), 'html.parser')
        link = html.select_one('a.proxima')
        assert link['href'] == '/preview/actuacoes/2027/2027-01-08-reitoria-da-universidade-do-minho/#repertorio'
        assert link.time['datetime'] == '2027-01-08'
        assert link.strong.text == 'Concerto de 35 anos da ARCUM'
        assert 'Reitoria da Universidade do Minho' in link.text
    assert '2027-01-08' not in actuacoes.proxima('', date(2027, 1, 9))
