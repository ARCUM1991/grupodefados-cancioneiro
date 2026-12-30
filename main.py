"""Cancioneiro do Grupo de Fados; leitores e catálogo do Manual do Ensaiador."""
import json
import re
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from biblioteca import preparar
from biblioteca import catalogo, render, interactiva, navegacao, urls, inicio, capa_musica, pagina_musica, fados_visual, actuacoes, cifras, discografia, audio_cd


def define_env(env):
    cat = catalogo.carregar('catalogo')
    errors = catalogo.validar(cat)
    if errors:
        raise RuntimeError('\n'.join(errors))
    root = urlparse(env.conf.get('site_url') or '/').path.rstrip('/')
    if cat.config.get('base_url') == '/material':
        cat.config['base_url'] = root + '/material'
    escolha = render.escolha_do_meu_instrumento(cat)
    escolha = re.sub(r'<optgroup label="Vozes">.*?</optgroup>', '<option value="vozes">Voz</option>', escolha)
    env.conf.setdefault('extra', {})['configuracao_instrumento'] = escolha
    context = render.Contexto(root, {p.relative_to(Path('docs')).as_posix() for p in Path('docs').rglob('*.md')})
    def song():
        return cat.musicas[env.page.file.src_uri.split('/')[1]]
    @env.macro
    def material():
        return render.material(cat, song().slug)
    @env.macro
    def instrumentos_musica():
        return render.material_por_instrumento(cat, song().slug)
    @env.macro
    def partitura():
        return interactiva.seccao(cat, song().slug)
    @env.macro
    def colecao(slug):
        return render.colecao(cat, slug)
    @env.macro
    def por_instrumento():
        return render.por_instrumento(cat, context)
    @env.macro
    def fontes_musica():
        links = list(dict.fromkeys(f.origem for f in song().ficheiros if f.origem))
        escola = json.loads(Path('catalogo/fontes-escola.json').read_text()).get(song().slug)
        referencia = (f'<p><a href="{escape(escola["url"],quote=True)}" target="_blank" rel="noopener">Cifra de referência · Escola de Fado de Coimbra</a></p>' if escola else '')
        originais = '<details class="fontes"><summary>Consultar os originais na Drive</summary><ul>'+''.join(f'<li><a href="{escape(u,quote=True)}" target="_blank" rel="noopener">Original {i+1}</a></li>' for i,u in enumerate(links))+'</ul></details>' if links else ''
        imagem = json.loads(Path('catalogo/cifras-fornecidas.json').read_text()).get(song().slug)
        fornecida = f'<p><a href="{root}/{imagem}">Imagem da cifra fornecida pelo grupo</a></p>' if imagem else ''
        return '## Fontes\n\n'+fornecida+referencia+originais
    @env.macro
    def indice_fados():
        return fados_visual.indice(cat, root)
    @env.macro
    def pagina_discografia():
        return discografia.pagina(discografia.carregar(Path("catalogo/discografia.yaml")), root).replace("O que a Tuna gravou", "O que o Grupo de Fados gravou")
    @env.macro
    def indice_actuacoes():
        return actuacoes.indice(root)
    @env.macro
    def retomar_concerto():
        return actuacoes.retoma(root, cat.musicas)
    @env.macro
    def proxima_actuacao():
        return actuacoes.proxima(root, datetime.now(ZoneInfo('Europe/Lisbon')).date())
    @env.macro
    def pagina_actuacao(slug):
        return actuacoes.pagina(slug, root, cat.musicas)
    @env.macro
    def cena_da_capa():
        fotos = [inicio.miniatura(f['id'], root) for f in actuacoes.fotografias_destaque()]
        return inicio.cena_da_capa(fotos)
    @env.macro
    def montra():
        return fados_visual.montra(cat, root)
    @env.macro
    def localizador():
        albuns = discografia.carregar(Path('catalogo/discografia.yaml'))
        entradas = [{'t':m.titulo,'u':f'{root}/musicas/{m.slug}/','g':'Música',
                     'p':discografia.chave_procura(m, albuns)} for m in cat.musicas.values()]
        entradas += [{'t':t,'u':root+'/'+u,'g':'Secção','p':navegacao.sem_acentos(t)} for t,u in [
            ('Músicas','musicas/'),('Guias e instrumentos','instrumentos/'),('Actuações','actuacoes/'),
            ('Discografia','discografia/'),('Sobre','sobre/')]]
        entradas += [{'t':e['titulo'],'u':actuacoes.url(e,root),'g':'Actuação','data':e['data'],
                      'p':navegacao.sem_acentos(' '.join([e['titulo'],e.get('local',''),e['data']]))} for e in actuacoes.carregar()]
        return navegacao.localizador(entradas)


def on_post_page_macros(env):
    cat = catalogo.carregar('catalogo')
    path = env.page.file.src_uri
    m = catalogo.musica_da_pagina(cat, path)
    if not m:
        return
    cf = cifras.ficheiro(Path('docs'), m.slug)
    cifra = cf.read_text() if cf.exists() else None
    if cifra and m.ficha.get('tonalidade'):
        cifra = cifra.replace('<div class="chords"', '<div class="chords" data-tom-base="'+escape(m.ficha['tonalidade'], quote=True)+'"', 1)
    if cifra:
        env.markdown = cifras.inserir(env.markdown, cifras.seccao(cifra))
    tom, rotulo = capa_musica.tom(m.ficha, cifra)
    gravacoes = discografia.gravacoes(discografia.carregar(Path('catalogo/discografia.yaml')), m.slug)
    gravacao = None
    if gravacoes:
        album, faixa = gravacoes[0]
        raiz = urlparse(env.conf.get('site_url') or '/').path.rstrip('/')
        capa = f'{raiz}/_assets/images/{album.capa}' if album.capa else ''
        gravacao = capa_musica.Gravacao(album.titulo, album.ano, album.faixas.index(faixa)+1, faixa.spotify, capa, audio=faixa.audio)
    if gravacoes and faixa.audio:
        bloco = '\n\n## Áudio {#audio}\n\n' + audio_cd.leitor(faixa, raiz) + '\n\n'
        pos = env.markdown.find('\n## ')
        env.markdown = env.markdown[:pos] + bloco + env.markdown[pos:] if pos >= 0 else env.markdown + bloco
    env.markdown = capa_musica.capa(env.markdown, capa_musica.DadosCapa(ficha=m.ficha, tom=tom, rotulo_tom=rotulo, gravacao=gravacao))
    env.markdown = pagina_musica.com_atalhos(pagina_musica.sem_seccoes_vazias(env.markdown))
    ordem=sorted(cat.musicas.values(),key=lambda m:navegacao.sem_acentos(m.titulo))
    i=ordem.index(m)
    root=urlparse(env.conf.get('site_url') or '/').path.rstrip('/')
    env.markdown += '\n\n' + pagina_musica.sinalizar_erro(m.titulo)
    viz=lambda m:(m.titulo,urls.url_pagina(root,m.pagina))
    env.markdown += navegacao.vizinhas(viz(ordem[i-1]) if i else None,viz(ordem[i+1]) if i+1<len(ordem) else None)
    env.markdown += '\n' + actuacoes.navegacao_repertorio(m.slug, root, cat.musicas)


def on_post_build(env):
    inicio.gerar_miniaturas(Path(env.conf['site_dir']), actuacoes.fotografias_destaque())
    cifras.redirecionar(Path(env.conf['site_dir']), Path('docs'))
    urls.versionar_recursos(Path(env.conf['site_dir']))
    preparar.publicar(Path(env.conf['site_dir']))
