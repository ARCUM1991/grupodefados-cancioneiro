"""Actuações do grupo, com repertórios e álbuns fotográficos."""
import json
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import yaml
from .navegacao import sem_acentos, vizinhas
from .urls import url_pagina


def alinhamentos():
    for slug, alinhamento in yaml.safe_load(Path('catalogo/alinhamentos.yaml').read_text()).items():
        dia = date.fromisoformat(slug[:10])
        yield dict(alinhamento, slug=slug, data=dia.isoformat(), ano=str(dia.year))


def carregar():
    albuns = json.loads(Path('catalogo/actuacoes.json').read_text())
    eventos = {e['slug']: e for e in albuns}
    for evento in alinhamentos():
        eventos.setdefault(evento['slug'], dict(origem=None, fotos=[], ficheiros=[])).update(evento)
    return sorted(eventos.values(), key=lambda e: e['data'], reverse=True)


def fotografias_destaque():
    """Fotografias escolhidas pelo grupo para a capa animada."""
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


def proxima(root, hoje):
    """Primeira actuação com repertório, incluindo o próprio dia do concerto."""
    evento = next((e for e in reversed(carregar())
                   if e.get('repertorio') and e['data'] >= hoje.isoformat()), None)
    if not evento:
        return ''
    dia = date.fromisoformat(evento['data'])
    meses = ('Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
             'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro')
    local = escape(evento.get('local', ''))
    return (
        f'<a class="proxima" href="{url(evento, root)}#repertorio">'
        f'<time datetime="{dia}"><b>{dia.day}</b> {meses[dia.month - 1]} <span>{dia.year}</span></time>'
        '<span class="proxima__detalhes"><span class="proxima__rotulo">Próxima actuação</span>'
        f'<strong>{escape(evento["titulo"])}</strong>{local}'
        '<span class="proxima__atalho">Ver repertório</span></span></a>'
    )


def capa(e, root):
    if e['fotos']:
        return f'<img class="sem-lightbox" src="{imagem(foto_de_capa(e),root)}" alt="" loading="lazy" width="960" height="640">'
    rotulo = 'Repertório' if e.get('repertorio') else e['titulo']
    return f'<span class="cartazes__sem">{escape(rotulo)}</span>'


def indice(root):
    events=carregar()
    years=list(dict.fromkeys(e['ano'] for e in events))
    sections=[]
    for year in years:
        items=[e for e in events if e['ano']==year]
        cards=[]
        for e in items:
            local = e.get('local', '')
            search=escape(sem_acentos(f"{e['titulo']} {local} {data(e)}"),quote=True)
            count=f'{len(e["fotos"])} '+('fotografia' if len(e['fotos'])==1 else 'fotografias') if e['fotos'] else 'Sem fotografias'
            if e.get('repertorio') and not e['fotos']:
                n = len(e['repertorio'])
                count = f'{n} músicas' if n != 1 else '1 música'
            lugar = f'<span class="cartazes__ano">{escape(local)}</span>' if local else ''
            cards.append(f'<li data-procura="{search}" data-data="{escape(e["data"])}"><a href="{url(e,root)}"><span class="cartazes__capa">{capa(e,root)}</span><span class="cartazes__nome">{escape(e["titulo"])}</span>{lugar}<span class="cartazes__ano">{data(e)} · {count}</span></a></li>')
        label=year if year!='arquivo' else 'Arquivo histórico'
        unidade = 'álbum' if year == 'arquivo' else ('actuação' if len(items) == 1 else 'actuações')
        sections.append(f'<section class="festivais-anos__seccao" id="ano-{year}"><h2>{label} <small>{len(items)} {unidade}</small></h2><ul class="cartazes">{"".join(cards)}</ul></section>')
    nav='<nav class="festivais-anos__nav" aria-label="Ir para o ano">'+''.join(f'<a href="#ano-{y}" class="festivais-anos__marco">{y if y!="arquivo" else "Arquivo"}</a>' for y in years)+'</nav>'
    return ('<div class="festivais-anos actuacoes" data-actuacoes><label class="festivais-anos__procura">Procurar actuações<input type="search" placeholder="Nome, ano, data ou local" autocomplete="off"></label><p class="festivais-anos__resultado" role="status" aria-live="polite"></p><div class="festivais-anos__corpo"><div>'+''.join(sections)+'</div>'+nav+'</div><p class="festivais-anos__vazio" hidden>Nenhuma actuação encontrada. Experimenta outra pesquisa.</p></div>')


def _musica_no_repertorio(evento, i, root, musicas):
    entrada = evento['repertorio'][i]
    musica = musicas[entrada['slug']]
    contexto = urlencode({'actuacao': evento['slug'], 'ordem': i + 1})
    return musica.titulo, f'{url_pagina(root, musica.pagina)}?{contexto}'


def retoma(root, musicas):
    """Só as posições que ainda pertencem ao alinhamento podem ser retomadas."""
    links = []
    for evento in alinhamentos():
        entradas = evento['repertorio']
        for i, entrada in enumerate(entradas):
            titulo, destino = _musica_no_repertorio(evento, i, root, musicas)
            opcional = ' (opcional)' if entrada.get('opcional') else ''
            links.append(
                f'<a href="{escape(destino)}"><strong>Retomar concerto</strong>'
                f'<span>{i + 1} de {len(entradas)} · {escape(titulo)}{opcional}</span><small>{escape(evento["titulo"])}</small></a>'
            )
    if not links:
        return ''
    return ('<div class="retoma" data-search-exclude hidden>'
            f'<template>{"".join(links)}</template>'
            '<button type="button" aria-label="Esquecer posição do concerto">Esquecer</button></div>')


def repertorio(evento, root, musicas):
    linhas = []
    for i, entrada in enumerate(evento['repertorio']):
        titulo, destino = _musica_no_repertorio(evento, i, root, musicas)
        nota = ' *(opcional)*' if entrada.get('opcional') else ''
        linhas.append(f'{i + 1}. [{titulo}{nota}]({destino})')
    return '## Repertório\n\n' + '\n'.join(linhas) + '\n\n'


def navegacao_repertorio(slug, root, musicas):
    """Uma música pode integrar vários concertos ou repetir-se no mesmo."""
    blocos = []
    for evento in alinhamentos():
        entradas = evento['repertorio']

        def ligacao(i, rel, rotulo):
            titulo, destino = _musica_no_repertorio(evento, i, root, musicas)
            opcional = ' (opcional)' if entradas[i].get('opcional') else ''
            return (f'<a rel="{rel}" href="{escape(destino)}"><small>{rotulo}</small>'
                    f'{escape(titulo)}{opcional}</a>')

        for i, entrada in enumerate(entradas):
            if entrada['slug'] != slug:
                continue
            anterior = ligacao(i - 1, 'prev', '← Anterior') if i else ''
            seguinte = ligacao(i + 1, 'next', 'Seguinte →') if i + 1 < len(entradas) else ''
            opcional = ' (opcional)' if entrada.get('opcional') else ''
            blocos.append(
                f'<template data-actuacao="{escape(evento["slug"])}" data-ordem="{i + 1}" data-search-exclude>'
                '<nav class="ordem-actuacao" aria-label="Repertório da actuação">'
                f'<a class="ordem-actuacao__lista" href="{escape(url(evento, root))}#repertorio">'
                f'<span>{escape(evento["titulo"])}</span><b>{i + 1} de {len(entradas)}{opcional}</b></a>'
                f'{anterior}{seguinte}</nav></template>'
            )
    return '\n\n'.join(blocos)


def pagina(slug, root, musicas):
    events=carregar()
    e=next(e for e in events if e['slug']==slug)
    text=f'<p class="actuacao__data">{data(e)}</p>\n\n# {e["titulo"]}\n\n'
    if e.get('local'):
        text += f'{escape(e["local"])}\n\n'
    text+=f'[← Todas as actuações]({root}/actuacoes/)'
    if e['origem']:
        text+=f' · [Abrir álbum original na Drive]({e["origem"]})'
    text+='\n\n'
    if e.get('repertorio'):
        text+=repertorio(e, root, musicas)
        # Os pacotes só ficam disponíveis após a cópia do material pelo MkDocs.
        text+='<!-- preparar-concerto --><!-- fim-preparar -->\n\n'
    if e['fotos']:
        text+=f'## Fotografias\n\n{len(e["fotos"])} fotografias. Selecciona uma imagem para a ampliar.\n\n<div class="actuacao__galeria">'
        for i,f in enumerate(e['fotos'],1):
            alt=escape(f'{e["titulo"]} — fotografia {i}',quote=True)
            text+=f'<figure><img src="{imagem(f,root)}" alt="{alt}" loading="lazy" decoding="async" width="960" height="640"><figcaption><a href="{escape(f["url"],quote=True)}" target="_blank" rel="noopener">Original {i} ↗</a></figcaption></figure>'
        text+='</div>\n\n'
    elif e['origem']:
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
    # Cinco actuações presentes na selecção da capa, com as respectivas capas de álbum.
    import re
    fan=''.join(re.findall(r'<a .*?</a>',fan)[:5])
    return f'<section class="montra__bloco montra__festivais"><div class="montra__leque">{fan}</div><a class="montra__principal" href="{root}/actuacoes/"><span class="montra__numero">{len(events)}</span><span class="montra__titulo">actuações</span><span class="montra__nota">serenatas, concertos e memórias do grupo</span></a><ul class="montra__tipos"><li><a href="{root}/actuacoes/">Ver repertórios e fotografias por ano</a></li></ul></section>'
