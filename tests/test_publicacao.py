import json
from pathlib import Path
import pytest
from tools.verificar_publicacao import verificar


@pytest.fixture
def artifact(tmp_path):
    site=tmp_path/'site'; site.mkdir()
    (site/'index.html').write_text('<h1>Grupo</h1>')
    page=site/'musicas/teste/index.html'; page.parent.mkdir(parents=True)
    audio=site/'material/teste.mp3'; audio.parent.mkdir(); audio.write_bytes(b'ID3'+b'x'*2000)
    models=[{'id':i,'points':[{'time':0},{'time':10}]} for i in ['periodicidade','batidas','plp']]
    audio.with_suffix('.json').write_text(json.dumps({'duration':10,'models':models}))
    page.write_text('<audio src="/grupo/material/teste.mp3"></audio><section data-analise="/grupo/material/teste.json">'+''.join(f'<div data-modelo="{m["id"]}"></div>' for m in models)+'</section>')
    cat=tmp_path/'discografia.yaml'
    cat.write_text('albuns:\n- titulo: CD\n  ano: 1992\n  spotify: AAAAAAAAAAAA\n  faixas:\n  - titulo: Teste\n    slug: teste\n    spotify: BBBBBBBBBBBB\n    audio: material/teste.mp3\n')
    return site,cat,page


def test_artefacto_com_prefixo_correcto(artifact):
    site,cat,_=artifact
    assert verificar(site,'https://grupo.github.io/grupo/',cat)[0]==1


def test_artefacto_rejeita_prefixo_errado(artifact):
    site,cat,_=artifact
    with pytest.raises(ValueError,match='endereço de áudio incorrecto'):
        verificar(site,'https://grupo.example/',cat)


def test_artefacto_rejeita_modelo_em_falta(artifact):
    site,cat,page=artifact
    page.write_text(page.read_text().replace('data-modelo="plp"','data-modelo="outro"'))
    with pytest.raises(ValueError,match='três gráficos'):
        verificar(site,'https://grupo.github.io/grupo/',cat)


def test_artefacto_rejeita_curva_incompleta(artifact):
    site,cat,_=artifact
    path=site/'material/teste.json'; data=json.loads(path.read_text());data['models'][1]['points'][-1]['time']=9
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='curva batidas incompleta'):
        verificar(site,'https://grupo.github.io/grupo/',cat)
