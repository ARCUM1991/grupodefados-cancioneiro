import json
from pathlib import Path
from biblioteca import discografia, audio_cd, capa_musica


def test_cd_completo_com_audio_e_analise():
    faixas = discografia.carregar(Path('catalogo/discografia.yaml'))[0].faixas
    assert len(faixas) == 12
    for f in faixas:
        path = Path('docs') / f.audio
        assert path.stat().st_size > 1000000
        data = json.loads(path.with_suffix('.json').read_text())
        assert data['duration'] > 120
        assert data['version'] == 4
        assert [m['id'] for m in data['models']] == ['periodicidade', 'batidas', 'plp']
        assert data['models'][0]['points'] == data['points']
        for model in data['models']:
            points = model['points']
            assert len(points) > 400
            assert points[0]['time'] == 0
            assert abs(points[-1]['time'] - data['duration']) < .001
            assert all(p['bpm'] > 0 and isinstance(p['estimated'], bool) for p in points)
            assert all(a['time'] < b['time'] for a,b in zip(points,points[1:]))
        assert data['models'][1]['points'] != data['models'][2]['points']
        assert data['points'][0]['time'] == 0
        assert abs(data['points'][-1]['time'] - data['duration']) < .001
        assert all(p['bpm'] is not None and isinstance(p['estimated'], bool) for p in data['points'])
        assert all(0 <= p['time'] <= data['duration'] for p in data['points'])
        assert all(p['bpm'] is None or 50 <= p['bpm'] <= 180 for p in data['points'])
        html = audio_cd.leitor(f, '/teste')
        assert f'/teste/{f.audio}' in html
        assert 'preload="none"' in html
        assert html.count('class="audio-cd__modelo"') == 3
        assert all(f'data-modelo="{name}"' in html for name in ['periodicidade', 'batidas', 'plp'])
        assert 'ainda não revisto' in html


def test_capa_com_audio_local_aponta_para_leitor():
    g = capa_musica.Gravacao('Disco',1992,1,'AAAAAAAAAAAA',audio='audio.mp3')
    html = capa_musica._disco(g)
    assert 'href="#audio"' in html
    assert 'data-id=' not in html
