"""Conteúdo do Grupo de Fados nos componentes visuais do manual de referência."""
from html import escape
from pathlib import Path
from . import lista_musicas, navegacao, actuacoes, discografia, capa_musica, render


def musicas_do_cd():
    return {f.slug for a in discografia.carregar(Path('catalogo/discografia.yaml')) for f in a.faixas if f.slug}


def indice(cat, root):
    albuns = discografia.carregar(Path('catalogo/discografia.yaml'))
    album_por_musica = {f.slug: a for a in albuns for f in a.faixas if f.slug}
    cd = set(album_por_musica)
    musicas = sorted(cat.musicas.values(), key=lambda m: navegacao.sem_acentos(m.titulo))
    duracoes = {f.slug: f.duracao for a in albuns for f in a.faixas if f.slug and f.duracao}
    tons = {}
    formatos = {}
    instrumentos = {}
    for m in musicas:
        cifra = Path('docs/musicas') / m.slug / 'cifra.md'
        tons[m.slug] = capa_musica.tom(m.ficha, cifra.read_text() if cifra.exists() else None)
        formatos[m.slug] = [valor for valor, disponivel in (
            ('cifra', cifra.exists()), ('pdf', any(f.extensao == 'pdf' for f in m.ficheiros)),
            ('partitura', m.partitura_interactiva), ('cd', m.slug in cd),
        ) if disponivel]
        instrumentos[m.slug] = render.material_dos_instrumentos(m)
    def cartao(m):
        tipo = 'cd' if m.slug in cd else 'fora-cd'
        partes = []
        if m.slug in duracoes: partes.append(duracoes[m.slug])
        if m.ficha.get('musica'): partes.append(f"Música: {m.ficha['musica']}")
        tonalidade, rotulo = tons[m.slug]
        origem = 'Tom estimado' if rotulo == 'Cifra em' else 'Tom'
        tom_legivel = (f'<span class="lista-musicas__origem">{origem}: '
                       f'<span data-nota="{escape(tonalidade)}">{escape(tonalidade)}</span></span>') if tonalidade else ''
        album = album_por_musica.get(m.slug)
        marca_agua = (f'<img class="lista-musicas__marca-agua sem-lightbox" src="{root}/_assets/images/{escape(album.capa, quote=True)}" alt="" aria-hidden="true" loading="lazy" decoding="async">') if album and album.capa else ''
        etiqueta = '<span class="lista-musicas__tipo">CD: Serenata</span>' if tipo == 'cd' else ''
        procura = discografia.chave_procura(m, albuns)
        return (f'<a class="lista-musicas__quadrado" data-tipo="{tipo}" data-genero="{'instrumental' if m.instrumental else 'fado'}" '
                f'data-formatos="{" ".join(formatos[m.slug])}" data-instrumentos="{escape(" ".join(instrumentos[m.slug]))}" '
                f'data-procura="{escape(procura, quote=True)}" href="{root}/musicas/{m.slug}/">'
                f'{marca_agua}{etiqueta}{tom_legivel}'
                f'<span class="lista-musicas__nome">{escape(m.titulo)}</span>'
                f'<span class="lista-musicas__meta">{escape(" · ".join(partes))}</span></a>')
    def seccao(titulo, ms, ident='', tonalidade=''):
        nome = f'<span>Em <span data-nota="{escape(tonalidade, quote=True)}">{escape(tonalidade)}</span></span>' if tonalidade else escape(titulo)
        return (f'<section class="lista-musicas__seccao"{ident}><h2>{nome} <small>{len(ms)} músicas</small></h2>'
                f'<div class="lista-musicas__grelha">{"".join(cartao(m) for m in ms)}</div></section>')
    principal = [m for m in musicas if m.slug in cd]
    instrumentais = [m for m in musicas if m.instrumental]
    fados = [m for m in musicas if not m.instrumental]
    fotos = actuacoes.fotografias_destaque()[:3]
    leque = ''.join(f'<img src="{actuacoes.imagem(f,root)}" alt="" class="sem-lightbox">' for f in fotos)
    faixa = ('<div class="lista-musicas__faixa"><p class="lista-musicas__sobre">Grupo de Fados da ARCUM</p>'
             f'<h1 class="lista-musicas__titulo">Músicas</h1><span class="lista-musicas__total" aria-hidden="true">{len(musicas)}</span>'
             f'<div class="lista-musicas__leque" aria-hidden="true">{leque}</div>'+lista_musicas._caixa('faixa')+
             '<dl class="lista-musicas__numeros">'+''.join(f'<div><dt>{label}</dt><dd>{n}</dd></div>' for label,n in [
                 ('CD: Serenata',len(principal)),('Instrumental',len(instrumentais)),
                 ('Fado',len(fados))])+'</dl></div>')
    ordens = '<div class="lista-musicas__ordens" role="group" aria-label="Ordenar"><button type="button" data-ordem="az" aria-pressed="true">A–Z</button><button type="button" data-ordem="tom" aria-pressed="false">Tom</button></div>'
    filtros = '<div class="lista-musicas__tipos" role="group" aria-label="Filtrar músicas">'+''.join(
        f'<button type="button" data-tipo="{key}" aria-pressed="{str(not key).lower()}">{label}<small>{n}</small></button>'
        for key,label,n in [('', 'Todas',len(musicas)),('cd','CD: Serenata',len(principal)),('instrumental','Instrumental',len(instrumentais)),('fado','Fado',len(fados))])+'</div>'
    def opcoes(nomes, disponiveis):
        linhas = []
        for valor, nome in nomes.items():
            total = sum(valor in conjunto for conjunto in disponiveis.values())
            if total:
                linhas.append(f'<option value="{escape(valor)}">{escape(nome)} ({total})</option>')
        return ''.join(linhas)
    formatos_html = opcoes({'cifra': 'Cifra', 'pdf': 'PDF', 'partitura': 'Partitura interactiva', 'cd': 'Áudio do CD'}, formatos)
    filtros += (
        '<details class="lista-musicas__material"><summary>Formato e instrumento<span></span></summary>'
        '<div><label>Formato<select class="lista-musicas__formato"><option value="">Todos os formatos</option>'
        f'{formatos_html}</select></label>'
        '<label>Instrumento<select class="lista-musicas__instrumento"><option value="">Todos os instrumentos</option>'
        f'{opcoes(cat.instrumentos, instrumentos)}</select></label>'
        '<button type="button" class="lista-musicas__limpar">Limpar tudo</button></div></details>'
    )
    letras = sorted({navegacao.sem_acentos(m.titulo)[0].upper() for m in musicas})
    az = ''.join(seccao(letra,[m for m in musicas if navegacao.sem_acentos(m.titulo).startswith(letra.lower())],f' id="letra-{letra.lower()}"') for letra in letras)
    az += '<nav class="lista-musicas__letras" aria-label="Ir para a letra">'+''.join(f'<a href="#letra-{l.lower()}">{l}</a>' for l in letras)+'</nav>'
    por_tom = {}
    for m in musicas:
        por_tom.setdefault(tons[m.slug][0], []).append(m)
    notas = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    def ordem_tom(t):
        alteracao = 1 if '♯' in t else -1 if '♭' in t else 0
        return ((notas.get(t[:1], 0) + alteracao) % 12, t.endswith('m'), t)
    tom = ''.join(seccao(f'Em {t}', por_tom[t], tonalidade=t) for t in sorted(filter(None, por_tom), key=ordem_tom))
    if '' in por_tom:
        tom += seccao('Sem tom indicado', por_tom[''])
    return ('<div class="lista-musicas" data-search-exclude>'+faixa+'<div class="lista-musicas__barra">'+lista_musicas._caixa('barra')+ordens+'</div>'+filtros+
            '<p class="lista-musicas__descricao" aria-live="polite"></p><p class="lista-musicas__resultado md-visually-hidden" role="status"></p>'+
            '<div class="lista-musicas__vista" data-ordem="tom">'+tom+'</div>'+
            '<div class="lista-musicas__vista" data-ordem="az">'+az+'</div>'+
            '<div class="lista-musicas__vazio" hidden><p>Nenhuma música encontrada.</p>'
            '<button type="button" class="lista-musicas__remover">Remover filtros</button></div></div>')


def montra(cat, root):
    no_cd = len(musicas_do_cd() & cat.musicas.keys())
    interactivas=sum(bool(m.partitura_interactiva) for m in cat.musicas.values())
    return (f'<div class="montra"><section class="montra__bloco montra__musicas"><a class="montra__principal" href="{root}/musicas/">'
            f'<span class="montra__numero">{len(cat.musicas)}</span><span class="montra__titulo">músicas</span>'
            '<span class="montra__nota">letras, cifras, tablaturas e guias do grupo</span></a>'
            f'<ul class="montra__tipos"><li><a href="{root}/musicas/#cd"><strong>{no_cd}</strong> no CD: Serenata</a></li>'
            f'<li><a href="{root}/instrumentos/#partituras"><strong>{interactivas}</strong> partituras interactivas</a></li></ul></section>'
            + actuacoes.montra(root) + '</div>')
