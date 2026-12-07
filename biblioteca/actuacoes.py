"""Arquivo fotográfico do grupo, nos componentes visuais dos festivais."""
import json
from datetime import date
from html import escape
from pathlib import Path
from .navegacao import sem_acentos, vizinhas


def carregar():
    return sorted(json.loads(Path('catalogo/actuacoes.json').read_text()),key=lambda e:e['data'],reverse=True)


def fotografias_destaque():
    """Selecção editorial de retratos e planos de instrumentos para a capa."""
    ids = json.loads(Path('catalogo/fotografias-destaque.json').read_text())
    fotos = {f['id']: f for e in carregar() for f in e['fotos']}
    return [fotos[ident] for ident in ids]


def foto_de_capa(e):
    capas = json.loads(Path('catalogo/capas-actuacoes.json').read_text())
    ident = capas.get(e['slug'])
    if ident:
        return next(f for f in e['fotos'] if f['id'] == ident)
    return e['fotos'][0]


def url(e, root):
    return f"{root}/actuacoes/{e['ano']}/{e['slug']}/"


def imagem(f, root):
    return f"{root}/_assets/images/actuacoes/{f['id']}.jpg"


def data(e):
    return date.fromisoformat(e['data']).strftime('%d/%m/%Y') if e['data'] else 'Arquivo histórico · datas diversas'


def capa(e, root):
    if e['fotos']:
        return f'<img class="sem-lightbox" src="{imagem(foto_de_capa(e),root)}" alt="" loading="lazy" width="960" height="640">'
    return f'<span class="cartazes__sem">{escape(e["titulo"])}</span>'


def indice(root):
    events=carregar()
    years=list(dict.fromkeys(e['ano'] for e in events))
    sections=[]
    for year in years:
        items=[e for e in events if e['ano']==year]
        cards=[]
        for e in items:
            search=escape(sem_acentos(e['titulo']+' '+data(e)),quote=True)
            count=f'{len(e["fotos"])} '+('fotografia' if len(e['fotos'])==1 else 'fotografias') if e['fotos'] else 'Sem fotografias'
            cards.append(f'<li data-procura="{search}"><a href="{url(e,root)}"><span class="cartazes__capa">{capa(e,root)}</span><span class="cartazes__nome">{escape(e["titulo"])}</span><span class="cartazes__ano">{data(e)} · {count}</span></a></li>')
        label=year if year!='arquivo' else 'Arquivo histórico'
        sections.append(f'<section class="festivais-anos__seccao" id="ano-{year}"><h2>{label} <small>{len(items)} '+('álbum' if year=='arquivo' else 'actuações')+f'</small></h2><ul class="cartazes">{"".join(cards)}</ul></section>')
    nav='<nav class="festivais-anos__nav" aria-label="Ir para o ano">'+''.join(f'<a href="#ano-{y}" class="festivais-anos__marco">{y if y!="arquivo" else "Arquivo"}</a>' for y in years)+'</nav>'
    return ('<div class="festivais-anos actuacoes" data-actuacoes><label class="festivais-anos__procura">Procurar actuações<input type="search" placeholder="Nome, ano, data ou local" autocomplete="off"></label><p class="festivais-anos__resultado" role="status" aria-live="polite"></p><div class="festivais-anos__corpo"><div>'+''.join(sections)+'</div>'+nav+'</div><p class="festivais-anos__vazio" hidden>Nenhuma actuação encontrada. Experimenta outra pesquisa.</p></div>')


def pagina(slug,root):
    events=carregar()
    e=next(e for e in events if e['slug']==slug)
    text=f'<p class="actuacao__data">{data(e)}</p>\n\n# {e["titulo"]}\n\n'
    text+=f'[← Todas as actuações]({root}/actuacoes/) · [Abrir álbum original na Drive]({e["origem"]})\n\n'
    if e['fotos']:
        text+=f'## Fotografias\n\n{len(e["fotos"])} fotografias. Selecciona uma imagem para a ampliar.\n\n<div class="actuacao__galeria">'
        for i,f in enumerate(e['fotos'],1):
            alt=escape(f'{e["titulo"]} — fotografia {i}',quote=True)
            text+=f'<figure><img src="{imagem(f,root)}" alt="{alt}" loading="lazy" decoding="async" width="960" height="640"><figcaption><a href="{escape(f["url"],quote=True)}" target="_blank" rel="noopener">Original {i} ↗</a></figcaption></figure>'
        text+='</div>\n\n'
    else:
        text+='Esta actuação está registada na Drive, mas a pasta ainda não contém fotografias.\n\n'
    other=[f for f in e['ficheiros'] if f not in e['fotos']]
    if other:
        text+='## Outros registos\n\n'+''.join(f'- [{f["nome"]}]({f["url"]})\n' for f in other)+'\n'
    i=events.index(e)
    neighbor=lambda x:(x['titulo'],url(x,root))
    return text+vizinhas(neighbor(events[i-1]) if i else None,neighbor(events[i+1]) if i+1<len(events) else None)


def montra(root):
    events=[e for e in carregar() if e['data']]
    escolhidas = {f['id'] for f in fotografias_destaque()}
    destaques = [e for e in events if any(f['id'] in escolhidas for f in e['fotos'])]
    fan=''.join(f'<a href="{url(e,root)}" title="{escape(e["titulo"],quote=True)}">{capa(e,root)}</a>' for e in destaques)
    # Cinco actuações com retratos seleccionados, mantendo o leque do original.
    import re
    fan=''.join(re.findall(r'<a .*?</a>',fan)[:5])
    return f'<section class="montra__bloco montra__festivais"><div class="montra__leque">{fan}</div><a class="montra__principal" href="{root}/actuacoes/"><span class="montra__numero">{len(events)}</span><span class="montra__titulo">actuações</span><span class="montra__nota">serenatas, concertos e memórias do grupo</span></a><ul class="montra__tipos"><li><a href="{root}/actuacoes/">Explorar as fotografias por ano</a></li></ul></section>'
