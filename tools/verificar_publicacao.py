"""Confirma o conteúdo do artefacto que será enviado para o GitHub Pages."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.parse import urlparse

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from biblioteca.discografia import carregar


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.models=[]
        self.audio=[]
        self.analysis=[]

    def handle_starttag(self,tag,attributes):
        attrs=dict(attributes)
        if 'data-modelo' in attrs: self.models.append(attrs['data-modelo'])
        if tag=='audio': self.audio.append(attrs.get('src'))
        if 'data-analise' in attrs: self.analysis.append(attrs['data-analise'])


def verificar(site, site_url, catalogo=Path('catalogo/discografia.yaml')):
    if not (site/'index.html').is_file(): raise ValueError('Falta a página inicial.')
    prefix=urlparse(site_url).path.rstrip('/')
    total=0
    for path in site.rglob('*'):
        if path.is_symlink(): raise ValueError(f'Ligação simbólica no artefacto: {path}')
        if path.is_file(): total+=path.stat().st_size
    if total>1_000_000_000: raise ValueError('O site excede o limite de 1 GB do GitHub Pages.')
    faixas=[f for a in carregar(catalogo) for f in a.faixas if f.audio]
    if not faixas: raise ValueError('O catálogo não contém as gravações do CD.')
    for faixa in faixas:
        page=site/'musicas'/faixa.slug/'index.html'
        parser=Pagina(); parser.feed(page.read_text())
        if parser.models!=['periodicidade','batidas','plp']:
            raise ValueError(f'{faixa.slug}: faltam os três gráficos empilhados.')
        if f'{prefix}/{faixa.audio}' not in parser.audio:
            raise ValueError(f'{faixa.slug}: endereço de áudio incorrecto para {prefix or "/"}.')
        if parser.analysis!=[f'{prefix}/{faixa.audio.removesuffix(".mp3")}.json']:
            raise ValueError(f'{faixa.slug}: endereço da análise incorrecto.')
        mp3=site/faixa.audio
        if mp3.stat().st_size<1000: raise ValueError(f'{mp3}: áudio vazio ou ponteiro LFS.')
        data=json.loads(mp3.with_suffix('.json').read_text())
        if [m['id'] for m in data['models']]!=parser.models:
            raise ValueError(f'{faixa.slug}: modelos incoerentes com a página.')
        for model in data['models']:
            points=model['points']
            if not points or points[0]['time']!=0 or abs(points[-1]['time']-data['duration'])>.001:
                raise ValueError(f'{faixa.slug}: curva {model["id"]} incompleta.')
    return len(faixas),total


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--site-dir',type=Path,default=Path('site'))
    cli.add_argument('--site-url',default='/')
    args=cli.parse_args()
    count,size=verificar(args.site_dir,args.site_url)
    print(f'Artefacto validado: {count} faixas com 3 modelos, {size/1_000_000:.1f} MB.')
