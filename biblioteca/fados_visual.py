"""Conteúdo do Grupo de Fados nos componentes visuais do manual de referência."""
from html import escape
from pathlib import Path
from . import lista_musicas, navegacao, actuacoes, discografia


def musicas_do_cd():
    return {f.slug for a in discografia.carregar(Path('catalogo/discografia.yaml')) for f in a.faixas if f.slug}


def indice(cat, root):
    cd = musicas_do_cd()
    musicas = sorted(cat.musicas.values(), key=lambda m: navegacao.sem_acentos(m.titulo))
    def cartao(m):
        tipo = 'cd' if m.slug in cd else 'fora-cd'
        pdfs = sum(f.extensao == 'pdf' for f in m.ficheiros)
        guias = sum(f.tipo in ('guia', 'audio') for f in m.ficheiros)
        partes = (['letra e acordes'] if (Path('docs/musicas') / m.slug / 'cifra.md').exists() else ([f'{pdfs} PDF'] if pdfs else [])) + ([f'{guias} ' + ('guia' if guias == 1 else 'guias')] if guias else [])
        if m.slug in cd: partes.append('gravação no CD')
        if m.partitura_interactiva: partes.append('partitura interactiva')
        procura = navegacao.sem_acentos(' '.join([m.titulo, *m.nomes_alternativos, *m.ficha.values()]))
        return (f'<a class="lista-musicas__quadrado" data-tipo="{tipo}" data-procura="{escape(procura, quote=True)}" href="{root}/musicas/{m.slug}/">'
                f'<span class="lista-musicas__tipo">{"No CD" if tipo == "cd" else "Fora do CD"}</span>'
                f'<span class="lista-musicas__nome">{escape(m.titulo)}</span>'
                f'<span class="lista-musicas__meta">{escape(" · ".join(partes))}</span></a>')
    def seccao(titulo, ms, ident=''):
        return (f'<section class="lista-musicas__seccao"{ident}><h2>{escape(titulo)} <small>{len(ms)} músicas</small></h2>'
                f'<div class="lista-musicas__grelha">{"".join(cartao(m) for m in ms)}</div></section>')
    principal = [m for m in musicas if m.slug in cd]
    arquivo = [m for m in musicas if m.slug not in cd]
    fotos = [e['fotos'][0] for e in actuacoes.carregar() if e['fotos']][:3]
    leque = ''.join(f'<img src="{actuacoes.imagem(f,root)}" alt="" class="sem-lightbox">' for f in fotos)
    faixa = ('<div class="lista-musicas__faixa"><p class="lista-musicas__sobre">Grupo de Fados da ARCUM</p>'
             f'<h1 class="lista-musicas__titulo">Músicas</h1><span class="lista-musicas__total" aria-hidden="true">{len(musicas)}</span>'
             f'<div class="lista-musicas__leque" aria-hidden="true">{leque}</div>'+lista_musicas._caixa('faixa')+
             '<dl class="lista-musicas__numeros">'+''.join(f'<div><dt>{label}</dt><dd>{n}</dd></div>' for label,n in [
                 ('No CD',len(principal)),('Fora do CD',len(arquivo)),
                 ('Interactivas',sum(bool(m.partitura_interactiva) for m in musicas))])+'</dl></div>')
    ordens = '<div class="lista-musicas__ordens" role="group" aria-label="Ordenar"><button type="button" data-ordem="palco" aria-pressed="true">Por CD</button><button type="button" data-ordem="az" aria-pressed="false">A–Z</button></div>'
    filtros = '<div class="lista-musicas__tipos" role="group" aria-label="Presença no CD">'+''.join(
        f'<button type="button" data-tipo="{key}" aria-pressed="{str(not key).lower()}">{label}<small>{n}</small></button>'
        for key,label,n in [('', 'Todas',len(musicas)),('cd','No CD',len(principal)),('fora-cd','Fora do CD',len(arquivo))])+'</div>'
    letras = sorted({navegacao.sem_acentos(m.titulo)[0].upper() for m in musicas})
    az = ''.join(seccao(letra,[m for m in musicas if navegacao.sem_acentos(m.titulo).startswith(letra.lower())],f' id="letra-{letra.lower()}"') for letra in letras)
    az += '<nav class="lista-musicas__letras" aria-label="Ir para a letra">'+''.join(f'<a href="#letra-{l.lower()}">{l}</a>' for l in letras)+'</nav>'
    return ('<div class="lista-musicas" data-search-exclude>'+faixa+'<div class="lista-musicas__barra">'+lista_musicas._caixa('barra')+ordens+'</div>'+filtros+
            '<p class="lista-musicas__descricao" aria-live="polite"></p><p class="lista-musicas__resultado md-visually-hidden" role="status"></p>'+
            '<div class="lista-musicas__vista" data-ordem="palco">'+seccao('No CD',principal,' id="no-cd"')+seccao('Fora do CD',arquivo,' id="fora-cd"')+'</div>'+
            '<div class="lista-musicas__vista" data-ordem="az">'+az+'</div>'+
            '<p class="lista-musicas__vazio" hidden>Nenhuma música com esse nome. Experimenta outro título ou escolhe «Todas».</p></div>')


def montra(cat, root):
    no_cd = len(musicas_do_cd() & cat.musicas.keys())
    interactivas=sum(bool(m.partitura_interactiva) for m in cat.musicas.values())
    return (f'<div class="montra"><section class="montra__bloco montra__musicas"><a class="montra__principal" href="{root}/musicas/">'
            f'<span class="montra__numero">{len(cat.musicas)}</span><span class="montra__titulo">músicas</span>'
            '<span class="montra__nota">letras, cifras, tablaturas e guias do grupo</span></a>'
            f'<ul class="montra__tipos"><li><a href="{root}/musicas/#no-cd"><strong>{no_cd}</strong> no CD</a></li>'
            f'<li><a href="{root}/instrumentos/"><strong>{interactivas}</strong> partituras interactivas</a></li></ul></section>'
            + actuacoes.montra(root) + '</div>')
