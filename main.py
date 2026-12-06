import json
import logging
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

# O mkdocs não põe a raiz do repo no caminho de importação; sem isto o
# `import biblioteca` falha e o plugin de macros ignora este módulo em silêncio.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from biblioteca import capa_musica as _capa_musica  # noqa: E402
from biblioteca import catalogo as _catalogo  # noqa: E402
from biblioteca import cifras as _cifras  # noqa: E402
from biblioteca import discografia as _discografia  # noqa: E402
from biblioteca import festivais_dados as _festivais_dados  # noqa: E402
from biblioteca import interactiva as _interactiva  # noqa: E402
from biblioteca import lista_musicas as _lista_musicas  # noqa: E402
from biblioteca import navegacao as _navegacao  # noqa: E402
from biblioteca import pagina_musica as _pagina_musica  # noqa: E402
from biblioteca import percussao as _percussao  # noqa: E402
from biblioteca import render as _render  # noqa: E402
from biblioteca import tablaturas as _tablaturas  # noqa: E402
from biblioteca import urls as _urls  # noqa: E402

_PAGINA_MUSICA = re.compile(r"^(?:labs/)?musicas/([^/]+)/")
_PAGINA_INDICE_MUSICA = re.compile(r"^musicas/([^/]+)/index\.md$")
log = logging.getLogger("mkdocs.plugins.festivais")
# Dados dos festivais lidos em define_env e usados em on_post_page_macros.
_FESTIVAIS: dict = {}
_CATALOGO: dict = {}
# Por página (endereço): os nomes sem acentos que on_post_build junta ao índice de pesquisa.
_PESQUISA_NOMES: dict[str, list[str]] = {}


def _no_repositorio(conf: dict, caminho: str, novo: str | None = None) -> str | None:
    """Endereço para editar um ficheiro do repositório no GitHub (caminho a partir da
    raiz, ex. catalogo/musicas/sonho.yaml); com ``novo``, para criar esse ficheiro
    na pasta ``caminho``."""
    repo, edit = conf.get("repo_url"), conf.get("edit_uri")
    if not (repo and edit):
        return None
    ramo = edit.strip("/").rsplit("/docs", 1)[0]  # "edit/main"
    if novo:
        return f"{repo.rstrip('/')}/{ramo.replace('edit/', 'new/', 1)}/{caminho}?filename={novo}"
    return f"{repo.rstrip('/')}/{ramo}/{caminho}"


def define_env(env):
    """
    This is the hook for the macros plugin.
    """

    # Load the YAML file
    with open("docs/_data.yaml", "r") as file:
        data = yaml.safe_load(file)

    # When the site is served under a sub-path (e.g. GitHub Pages at
    # /tum-manual-ensaiador/), root-relative paths like /_assets/... must
    # carry that prefix. For the production site the prefix is empty.
    base_path = urlparse(env.conf.get("site_url") or "/").path.rstrip("/")
    for key, value in data.items():
        if isinstance(value, str) and value.startswith("/"):
            data[key] = base_path + value

    # Make the data available as variables in the MkDocs environment
    env.variables.update(data)

    # ------------------------------------------------ biblioteca de material
    # O catálogo (catalogo/) é a fonte de verdade sobre músicas e ficheiros.
    # É lido e validado uma vez por build; nunca se acede à rede.
    cat = _catalogo.carregar("catalogo")
    erros = _catalogo.validar(cat)
    if erros:
        raise RuntimeError(
            "Catálogo inválido:\n" + "\n".join(f"  - {e}" for e in erros)
        )
    _CATALOGO["cat"] = cat
    _CATALOGO["percussao"] = _percussao.carregar(Path("catalogo/percussao.yaml"))
    _CATALOGO["discografia"] = _discografia.carregar(Path("catalogo/discografia.yaml"))

    docs = Path(env.conf["docs_dir"])
    ctx = _render.Contexto(
        raiz_site=base_path,
        paginas={p.relative_to(docs).as_posix() for p in docs.rglob("*.md")},
    )

    def _slug_da_pagina():
        pagina = getattr(env, "page", None)
        if pagina is None:
            return None
        # MkDocs expõe o caminho em page.file.src_uri; o Zensical em page.path.
        ficheiro = getattr(pagina, "file", None)
        caminho = getattr(ficheiro, "src_uri", None) or getattr(pagina, "path", None) or ""
        m = _PAGINA_MUSICA.match(caminho)
        return m.group(1) if m else None

    @env.macro
    def discografia():
        # Por música com página: o tipo e o tom, como na página Músicas.
        albuns = _CATALOGO["discografia"]
        info = {}
        for slug in {f.slug for a in albuns for f in a.faixas if f.slug}:
            m = cat.musicas.get(slug)
            if not m or m.pagina not in ctx.paginas:
                continue
            cifra = _cifras.ficheiro(docs, slug)
            tom, _ = _capa_musica.tom(m.ficha or {}, cifra.read_text(encoding="utf-8") if cifra.exists() else None)
            info[slug] = (m.classificacao or "", tom)
        return _discografia.pagina(albuns, base_path, info)

    @env.macro
    def percussao_kits():
        titulos = {s: m.titulo for s, m in cat.musicas.items()}
        return _percussao.pagina(_CATALOGO["percussao"], titulos, base_path)

    @env.macro
    def ficha(slug=None):
        return _render.ficha(cat, slug or _slug_da_pagina())

    @env.macro
    def material(slug=None):
        return _render.material(cat, slug or _slug_da_pagina())

    @env.macro
    def indice_musicas():
        # A página Músicas: uma entrada por música, com o que o cabeçalho de cada
        # música também mostra (tom, vezes em palco, gravação). Ver biblioteca/lista_musicas.py.
        albuns = _CATALOGO.get("discografia", [])
        entradas = []
        for m in cat.musicas.values():
            cifra = _cifras.ficheiro(docs, m.slug)
            tom, _ = _capa_musica.tom(m.ficha or {}, cifra.read_text(encoding="utf-8") if cifra.exists() else None)
            anos = _festivais_dados.anos_em_palco(m.slug, _FESTIVAIS["lista"]) if _FESTIVAIS else []
            gravada = _discografia.gravacoes(albuns, m.slug)
            album = gravada[0][0] if gravada else None
            entradas.append(_lista_musicas.Entrada(
                slug=m.slug, titulo=m.titulo, nomes=list(m.nomes_alternativos), tipo=m.classificacao or "",
                tom=tom, palco=len(anos), ultima=max(anos) if anos else 0,
                guias=len({f.instrumento for f in m.ficheiros if f.tipo == "guia"}),
                cifra=cifra.exists(),
                capa=f"{base_path}/_assets/images/{album.capa}" if album and album.capa else "",
                url=_urls.url_pagina(base_path, m.pagina) if m.pagina in ctx.paginas else "",
            ))
        capas = [f"{base_path}/_assets/images/{a.capa}" for a in sorted(albuns, key=lambda a: a.ano) if a.capa]
        return _lista_musicas.pagina(entradas, capas)

    @env.macro
    def por_instrumento():
        return _render.por_instrumento(cat, ctx)

    @env.macro
    def meu_instrumento():
        return _render.escolha_do_meu_instrumento(cat)

    @env.macro
    def estado_biblioteca():
        # as músicas sem letra no manual (nem na cifra, nem na página), tirando as instrumentais
        sem_letra = [
            m.slug
            for m in cat.musicas.values()
            if not m.instrumental
            and (docs / m.pagina).exists()
            and not _pagina_musica.tem_letra(
                (docs / m.pagina).read_text(encoding="utf-8"), _cifras.tem_cifra(docs, m.slug)
            )
        ]
        return _render.estado_biblioteca(cat, ctx, sem_letra)

    @env.macro
    def colecao(slug):
        return _render.colecao(cat, slug)

    # ------------------------------------------------------------- festivais
    # Os dados vivem no topo de cada página de festival (ver biblioteca/festivais_dados.py).
    festivais = _festivais_dados.carregar(docs)
    premios = list((yaml.safe_load(open("catalogo/premios.yaml", encoding="utf-8")) or {}).keys())
    fctx = _festivais_dados.Contexto(
        raiz=base_path,
        titulo_musica=lambda s: cat.musicas[s].titulo if s in cat.musicas else None,
    )
    _FESTIVAIS.update(lista=festivais, ctx=fctx, por_pagina={f.pagina: f for f in festivais})
    problemas = _festivais_dados.avisos(festivais, set(cat.musicas), set(premios))
    if problemas:
        # Informação, não aviso: não deve parar o build em modo estrito.
        log.info("Festivais: %d dados por rever:\n  %s", len(problemas), "\n  ".join(problemas))

    @env.macro
    def localizador():
        sa = _navegacao.sem_acentos
        entradas = [
            {"t": m.titulo, "u": f"{base_path}/musicas/{m.slug}/", "g": "Música",
             "p": " ".join(sa(n) for n in [m.titulo, *m.nomes_alternativos])}
            for m in sorted(cat.musicas.values(), key=lambda m: sa(m.titulo))
            if m.pagina in ctx.paginas
        ]
        entradas += [
            {"t": f.nome, "u": f"{base_path}/{f.pagina[:-3]}/", "g": f"Festival · {f.ano}",
             "p": f"{sa(f.nome)} {f.ano}"}
            for f in festivais
        ]
        entradas += [
            {"t": t, "u": f"{base_path}/{u}", "g": "Secção", "p": sa(t)}
            for t, u in [
                ("Músicas", "musicas/"), ("Festivais", "actuacoes/festivais/"),
                ("Palmarés", "actuacoes/festivais/premios/"), ("Instrumentos", "instrumentos/"),
                ("Percussão", "instrumentos/percussao/"), ("Material teórico", "instrumentos/teoria/"),
                ("Discografia", "discografia/"), ("Ensaiadores", "ensaiadores/"), ("Ensaios", "ensaios/"),
            ]
        ]
        return _navegacao.localizador(entradas)

    @env.macro
    def palmares():
        categorias = yaml.safe_load(Path("catalogo/categorias-premios.yaml").read_text(encoding="utf-8"))
        grafias = yaml.safe_load(Path("catalogo/premios.yaml").read_text(encoding="utf-8"))
        mapping = {
            nome: categoria
            for categoria, nomes in categorias.items()
            for canonico in nomes
            for nome in [canonico, *grafias.get(canonico, [])]
        }
        return _festivais_dados.palmares(festivais, fctx, list(categorias), mapping)

    def _miniatura_do_cartaz(f):
        from biblioteca import festivais as _fest

        cartaz = _fest.cartaz_de(docs / f.pagina)
        if not cartaz or not (docs / "_assets/images/posters" / cartaz).exists():
            return None
        return f"{base_path}/{_fest._miniatura(docs, cartaz)}"

    @env.macro
    def montra():
        from collections import Counter

        from biblioteca import inicio as _inicio

        por_classe = Counter(m.classificacao for m in cat.musicas.values())
        return _inicio.montra(por_classe, festivais, fctx, _miniatura_do_cartaz)

    @env.macro
    def cena_da_capa():
        from biblioteca import inicio as _inicio

        cartazes = [src for src in map(_miniatura_do_cartaz, festivais) if src]
        return _inicio.cena_da_capa(cartazes[:30])

    @env.macro
    def festivais_por_ano():
        from biblioteca import festivais as _fest
        return _fest.por_ano(festivais, docs, base_path)

    @env.macro
    def todos_os_festivais():
        from biblioteca import festivais as _fest

        def miniatura(f):
            cartaz = _fest.cartaz_de(docs / f.pagina)
            if not cartaz or not (docs / "_assets/images/posters" / cartaz).exists():
                return None
            return f"{base_path}/{_fest._miniatura(docs, cartaz)}"

        return _festivais_dados.tabela(festivais, fctx, miniatura)


def on_post_page_macros(env):
    """Depois das macros: as listas de festivais passam a grelha de cartazes."""
    from biblioteca import festivais as _festivais

    pagina = getattr(env, "page", None)
    if pagina is None:
        return
    ficheiro = getattr(pagina, "file", None)
    caminho = getattr(ficheiro, "src_uri", None) or getattr(pagina, "path", None) or ""
    raiz = urlparse(env.conf.get("site_url") or "/").path.rstrip("/")
    env.markdown = _festivais.transformar(
        env.markdown, caminho, Path(env.conf["docs_dir"]), raiz
    )

    # Pesquisa do site sem acentos: o título (e os outros nomes da música ou do
    # festival) sem acentos, guardados para o índice de pesquisa.
    _m = _PAGINA_INDICE_MUSICA.match(caminho)
    _mus = _CATALOGO["cat"].musicas.get(_m.group(1)) if _m and "cat" in _CATALOGO else None
    _fest = _FESTIVAIS.get("por_pagina", {}).get(caminho)
    _nomes = [getattr(pagina, "title", "") or ""]
    if _mus:
        _nomes += [_mus.titulo, *_mus.nomes_alternativos]
    if _fest is not None:
        _nomes.append(_fest.nome)
    # Pesquisa sem acentos: os nomes entram no índice no fim do build (on_post_build).
    _PESQUISA_NOMES[getattr(pagina, "url", "") or ""] = _navegacao.nomes_sem_acentos(*_nomes)
    _fim_da_pagina = ""
    # Anterior / seguinte: músicas por ordem alfabética, festivais por data.
    if _mus:
        ordem = sorted(_CATALOGO["cat"].musicas.values(), key=lambda x: _navegacao.sem_acentos(x.titulo))
        i = ordem.index(_mus)
        # x.pagina e não musicas/<slug>/: as músicas do Labs vivem em labs/musicas/
        viz = lambda x: (x.titulo, _urls.url_pagina(raiz, x.pagina))  # noqa: E731
        _fim_da_pagina = _navegacao.vizinhas(
            viz(ordem[i - 1]) if i > 0 else None, viz(ordem[i + 1]) if i + 1 < len(ordem) else None
        ) + _fim_da_pagina
    elif _fest is not None:
        lista = _FESTIVAIS["lista"]  # do mais recente para o mais antigo
        i = lista.index(_fest)
        viz = lambda x: (f"{x.curto} ({x.ano})", f"{raiz}/{x.pagina[:-3]}/")  # noqa: E731
        _fim_da_pagina = _navegacao.vizinhas(
            viz(lista[i + 1]) if i + 1 < len(lista) else None, viz(lista[i - 1]) if i > 0 else None,
            ("Festival anterior", "Festival seguinte"),
        ) + _fim_da_pagina

    # Encontraste um erro? Onde se corrige cada coisa (antes do anterior/seguinte).
    _contribuir = f"{raiz}/como-contribuir/#encontrei-um-erro"
    if _mus:
        _slug = _mus.slug
        _cifra = _cifras.ficheiro(Path(env.conf["docs_dir"]), _slug)
        _itens = [("Título, ficha, classificação e guias", f"catalogo/musicas/{_slug}.yaml",
                   _no_repositorio(env.conf, f"catalogo/musicas/{_slug}.yaml"))]
        if not _cifra.exists():
            _itens.append(("Acrescentar a cifra", f"docs/musicas/{_slug}/cifra.md",
                           _no_repositorio(env.conf, f"docs/musicas/{_slug}", novo="cifra.md")))
        elif _cifras.do_cancioneiro(_cifra.read_text(encoding="utf-8")):
            _itens.append(("Cifra", "no Cancioneiro da Tuna (o manual actualiza-se a partir dele)", None))
        else:
            _itens.append(("Cifra", f"docs/musicas/{_slug}/cifra.md",
                           _no_repositorio(env.conf, f"docs/musicas/{_slug}/cifra.md")))
        _itens.append(("Notas e texto da página", f"docs/{_mus.pagina}",
                       _no_repositorio(env.conf, f"docs/{_mus.pagina}")))
        _fim_da_pagina = _navegacao.onde_corrigir(_itens, _contribuir) + _fim_da_pagina
        # O lápis do tema abria o index.md, que quase só chama as macros: passa
        # a abrir o ficheiro do catálogo, onde está o que mais se corrige. As
        # notas e a cifra ficam nas ligações de "Encontraste um erro?".
        if getattr(pagina, "edit_url", None):
            pagina.edit_url = _itens[0][2]
    elif _fest is not None:
        _itens = [
            ("Datas, ensaiador, alinhamento, vídeos e prémios (no bloco festival: do topo)",
             f"docs/{_fest.pagina}", _no_repositorio(env.conf, f"docs/{_fest.pagina}")),
            ("Nomes dos prémios", "catalogo/premios.yaml", _no_repositorio(env.conf, "catalogo/premios.yaml")),
        ]
        _fim_da_pagina = (
            '<details class="festival-corrigir"><summary>Encontraste um erro?</summary>'
            + _navegacao.onde_corrigir(_itens, _contribuir) + '</details>' + _fim_da_pagina
        )

    # Página de um ano de festivais: resumo (festivais, prémios, músicas tocadas).
    _ano = re.match(r"^actuacoes/festivais/(\d{4})/index\.md$", caminho)
    if _ano and _FESTIVAIS:
        resumo = _festivais_dados.resumo_do_ano(_ano.group(1), _FESTIVAIS["lista"], _FESTIVAIS["ctx"])
        env.markdown = re.sub(r"^(# .*\n)", lambda mm: mm.group(1) + "\n" + resumo, env.markdown, count=1, flags=re.M)

    # Página de um festival: ficha, noites e prémios a partir dos dados do topo.
    festival = _FESTIVAIS.get("por_pagina", {}).get(caminho)
    if festival is not None:
        env.markdown = _festivais_dados.montar_pagina(env.markdown, festival, _FESTIVAIS["ctx"])
        env.markdown = env.markdown.rstrip() + _fim_da_pagina
        return

    m = _PAGINA_INDICE_MUSICA.match(caminho)

    # Página de uma música: o cabeçalho (faixa vermelha com o tom, os créditos, a
    # gravação mais recente e os factos). Ver biblioteca/capa_musica.py. Também
    # nas músicas que vivem fora de musicas/ (as do Labs): a ficha delas deixou
    # de mostrar os autores, que estão no cabeçalho.
    mus = _catalogo.musica_da_pagina(_CATALOGO["cat"], caminho) if "cat" in _CATALOGO else None
    if mus:
        f = mus.ficha or {}
        _cifra_md = _cifras.ficheiro(Path(env.conf["docs_dir"]), mus.slug)
        _tom, _rotulo = _capa_musica.tom(f, _cifra_md.read_text(encoding="utf-8") if _cifra_md.exists() else None)
        _gravada = _discografia.gravacoes(_CATALOGO.get("discografia", []), mus.slug)
        _gravacao = None
        if _gravada:
            _album, _faixa = _gravada[0]  # do álbum mais recente
            _gravacao = _capa_musica.Gravacao(
                _album.titulo, _album.ano, _album.faixas.index(_faixa) + 1, _faixa.spotify,
                capa=f"{raiz}/_assets/images/{_album.capa}" if _album.capa else "",
            )
            env.markdown = _discografia.sem_cartao_da_faixa(env.markdown, _faixa.spotify)
        env.markdown = _capa_musica.capa(
            env.markdown,
            _capa_musica.DadosCapa(
                classificacao=mus.classificacao or "",
                ficha=f,
                tom=_tom,
                rotulo_tom=_rotulo,
                gravacao=_gravacao,
                anos_em_palco=_festivais_dados.anos_em_palco(mus.slug, _FESTIVAIS["lista"]) if _FESTIVAIS else [],
            ),
        )

    # Página de uma música: a cifra primeiro (vem de cifra.md, ao lado).
    if m:
        docs = Path(env.conf["docs_dir"])

        def _editar(nome):
            if env.conf.get("repo_url") and env.conf.get("edit_uri"):
                return f"{env.conf['repo_url'].rstrip('/')}/{env.conf['edit_uri'].strip('/')}/musicas/{m.group(1)}/{nome}"
            return None

        if _cifras.tem_cifra(docs, m.group(1)):
            texto = _cifras.ficheiro(docs, m.group(1)).read_text(encoding="utf-8")
            env.markdown = _cifras.inserir(env.markdown, _cifras.seccao(texto, _editar("cifra.md")))
        # A partitura interactiva logo a seguir à cifra (antes da ficha).
        if "cat" in _CATALOGO:
            interactiva = _interactiva.seccao(_CATALOGO["cat"], m.group(1))
            if interactiva:
                env.markdown = _cifras.inserir(env.markdown, interactiva)
        # O que é de um instrumento (guias, tablatura de bandolim, percussão) fica
        # num painel por instrumento, depois da ficha e antes do material geral.
        sem_titulo = lambda bloco: re.sub(r"^## [^\n]*\n", "", bloco, count=1).strip()  # noqa: E731
        extras: dict[str, list[tuple[str, str]]] = {}
        if _tablaturas.tem_tablatura(docs, m.group(1)):
            texto = _tablaturas.ficheiro(docs, m.group(1)).read_text(encoding="utf-8")
            bloco = _tablaturas.seccao(texto, _editar("tablatura.md"))
            extras.setdefault("bandolim", []).append(("Tablatura {#tablatura}", sem_titulo(bloco)))
        if "percussao" in _CATALOGO:
            bloco = _percussao.seccao(_CATALOGO["percussao"], m.group(1), raiz)
            if bloco:
                extras.setdefault("percussao", []).append(("Percussão {#percussao}", sem_titulo(bloco)))
        if "cat" in _CATALOGO:
            env.markdown = _percussao.inserir(
                env.markdown, _render.material_por_instrumento(_CATALOGO["cat"], m.group(1), extras)
            )

    # Página de uma música: em que álbuns foi gravada.
    if m and _CATALOGO.get("discografia"):
        _da_musica = _CATALOGO["cat"].musicas.get(m.group(1)) if "cat" in _CATALOGO else None
        seccao = _discografia.seccao(
            _CATALOGO["discografia"], m.group(1), raiz,
            [_da_musica.titulo, *_da_musica.nomes_alternativos] if _da_musica else [],
        )
        if seccao:
            if "\n## Notas" in env.markdown:
                env.markdown = env.markdown.replace("\n## Notas", "\n" + seccao + "\n## Notas", 1)
            else:
                env.markdown = env.markdown.rstrip() + "\n\n" + seccao

    # Página de uma música: em que festivais foi tocada.
    if m and _FESTIVAIS:
        seccao = _festivais_dados.onde_tocamos(m.group(1), _FESTIVAIS["lista"], _FESTIVAIS["ctx"])
        if seccao:
            if "\n## Notas" in env.markdown:
                env.markdown = env.markdown.replace("\n## Notas", "\n" + seccao + "\n## Notas", 1)
            else:
                env.markdown = env.markdown.rstrip() + "\n\n" + seccao

    # Página de uma música: sem letra no manual, a secção «Letra» pede-a (com a
    # ligação para a escrever); as instrumentais não a pedem.
    if m and mus and not mus.instrumental and env.conf.get("repo_url") and env.conf.get("edit_uri"):
        if not _pagina_musica.tem_letra(env.markdown, _cifras.tem_cifra(Path(env.conf["docs_dir"]), mus.slug)):
            _url = f"{env.conf['repo_url'].rstrip('/')}/{env.conf['edit_uri'].strip('/')}/{mus.pagina}"
            env.markdown = _pagina_musica.com_letra_em_falta(env.markdown, _url)

    # Página de uma música: sem secções vazias e com os atalhos no topo.
    if m:
        env.markdown = _pagina_musica.com_atalhos(_pagina_musica.sem_seccoes_vazias(env.markdown))

    env.markdown = env.markdown.rstrip() + _fim_da_pagina


def on_post_build(env):
    """Depois do build: os endereços antigos das cifras reencaminham para a música,
    os scripts e estilos levam a versão no endereço, e o índice de pesquisa
    ganha as palavras sem acentos."""
    _cifras.redirecionar(Path(env.conf["site_dir"]), Path(env.conf["docs_dir"]))
    _urls.versionar_recursos(Path(env.conf["site_dir"]))
    indice = Path(env.conf["site_dir"]) / "search" / "search_index.json"
    if indice.exists():
        dados = json.loads(indice.read_text(encoding="utf-8"))
        n = _navegacao.indice_sem_acentos(dados, _PESQUISA_NOMES)
        indice.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log.info("Pesquisa sem acentos: %d entradas do índice com palavras sem acentos", n)
