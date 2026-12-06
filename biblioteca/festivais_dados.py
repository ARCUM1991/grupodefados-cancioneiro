"""Festivais: dados no topo de cada página e tudo o que se desenha a partir deles.

Cada página ``docs/actuacoes/festivais/<ano>/<festival>.md`` começa com um bloco
``festival:`` (ver ``specs/2026-11-16-festivais-dados-design.md``)::

    ---
    festival:
      nome: XVI Ciclone - Festival Internacional de Tunas Cidade de Angra do Heroísmo
      cidade: Angra do Heroísmo, Açores
      datas: 18 a 21 de Abril de 2024
      organizadora: TUSA - Tuna Universitas Scientiarum Agrariarum
      organizadora_url: https://www.facebook.com/tusaacores
      ensaiador: [Farruko, Benigni]
      stream: [{titulo: Dia 20, url: https://…}]
      participacao: extra-concurso        # omisso = a concurso
      formato: online                    # opcional; independente do concurso
      premios: [Melhor Porta-Estandarte]  # [] = nenhum; omisso = não se sabe
      noites:
        - nome: Noite de Espectáculo (Sábado)
          data: 2024-04-20
          local: Teatro Angrense
          video: t_f_LmjFqFI
          alinhamento:
            - {musica: sonho, t: 119}             # slug do catálogo; t = segundo no vídeo
            - {musica: [nem-as-paredes-confesso, adeus-e-sempre-adeus]}  # medley
            - {titulo: Odessa Bulgarish, url: https://…}  # sem página
    ---

Daqui saem: a ficha, as noites e os prémios de cada festival; o palmarés; a
tabela de todos os festivais; e, em cada música, "Onde a tocámos".
"""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Callable, Optional

import yaml

from .nomes import slugificar

PASTA = "actuacoes/festivais"
_PAGINA = re.compile(r"^actuacoes/festivais/(\d{4})/([^/]+)\.md$")
_FIGURA_FIM = re.compile(r"^</figure>\s*$", re.M)
_H1 = re.compile(r"^# .*$", re.M)


@dataclass
class Festival:
    ano: str
    slug: str
    pagina: str  # caminho relativo a docs/, ex.: actuacoes/festivais/2024/xvi-ciclone.md
    dados: dict = field(default_factory=dict)

    @property
    def nome(self) -> str:
        return str(self.dados.get("nome") or self.slug)

    @property
    def curto(self) -> str:
        partes = re.split(r"\s+[-–—]\s+", self.nome)
        curto = partes[0].strip()
        # "XI - Padrecos": o número sozinho não chega
        if len(partes) > 1 and re.fullmatch(r"[IVXLC]+|\d+º?", curto):
            curto = f"{curto} {partes[1].strip()}"
        return curto

    @property
    def participacao(self) -> str:
        return str(self.dados.get("participacao") or "a-concurso")

    @property
    def participacao_nome(self) -> str:
        return "Extra-concurso" if self.participacao == "extra-concurso" else "A concurso"

    @property
    def noites(self) -> list[dict]:
        return list(self.dados.get("noites") or [])

    @property
    def premios(self) -> Optional[list[str]]:
        p = self.dados.get("premios")
        return None if p is None else [str(x) for x in p]


# ----------------------------------------------------------------- leitura


def ler_dados(texto: str) -> dict:
    """O bloco ``festival:`` do topo de uma página (vazio se não houver)."""
    if not texto.startswith("---"):
        return {}
    partes = texto.split("\n---", 1)
    if len(partes) < 2:
        return {}
    meta = yaml.safe_load(partes[0][3:]) or {}
    return dict(meta.get("festival") or {})


def carregar(docs: Path) -> list[Festival]:
    """Todos os festivais, do mais recente para o mais antigo (ordem da pasta dentro do ano)."""
    out = []
    for f in sorted((docs / PASTA).glob("*/*.md")):
        if f.name == "index.md" or not re.fullmatch(r"\d{4}", f.parent.name):
            continue
        dados = ler_dados(f.read_text(encoding="utf-8"))
        pagina = f.relative_to(docs).as_posix()
        out.append(Festival(ano=f.parent.name, slug=f.stem, pagina=pagina, dados=dados))
    out.sort(key=lambda x: (x.ano, _primeira_data(x)), reverse=True)
    return out


def _primeira_data(f: Festival) -> str:
    datas = [str(n.get("data")) for n in f.noites if n.get("data")]
    return min(datas) if datas else ""


def musicas_de(item: dict) -> list[str]:
    m = item.get("musica")
    if not m:
        return []
    return [str(x) for x in (m if isinstance(m, list) else [m])]


# ------------------------------------------------------------- formatação


def _data(valor) -> str:
    if isinstance(valor, (_dt.date, _dt.datetime)):
        return valor.strftime("%d/%m/%Y")
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(valor))
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else str(valor)


def _minutos(t: int) -> str:
    return f"{t // 60}:{t % 60:02d}"


def _url_video(video: str, t: Optional[int] = None) -> str:
    return f"https://www.youtube.com/watch?v={video}" + (f"&t={t}s" if t else "")


def _icone(url: str) -> str:
    if "spotify" in url:
        return ":fontawesome-brands-spotify:{ .icon }"
    return ":fontawesome-brands-youtube:{ .icon }"


@dataclass
class Contexto:
    raiz: str  # sub-caminho do site, ex.: /tum-manual-ensaiador
    titulo_musica: Callable[[str], Optional[str]]  # slug -> título (None se não houver)

    def url(self, pagina: str) -> str:
        if pagina.endswith("index.md"):
            destino = pagina[: -len("index.md")]
        else:
            destino = pagina[: -len(".md")] + "/"
        return f"{self.raiz.rstrip('/')}/{destino}"


def _nome_item(item: dict, ctx: Contexto) -> str:
    partes = []
    for s in musicas_de(item):
        titulo = ctx.titulo_musica(s)
        partes.append(f"[{titulo}]({ctx.url(f'musicas/{s}/index.md')})" if titulo else s)
    nome = " + ".join(partes) or str(item.get("titulo") or "?")
    if item.get("nota"):
        nome += f" ({item['nota']})"
    return nome


def _item_md(item: dict, noite: dict, ctx: Contexto) -> str:
    nome = _nome_item(item, ctx)
    if item.get("url"):
        url = str(item["url"])
        rotulo = "Spotify" if "spotify" in url else "YouTube"
        return f'{_icone(url)} [{rotulo}]({url}){{:target="_blank"}} | {nome}'
    if item.get("t") is not None and noite.get("video"):
        t = int(item["t"])
        url = _url_video(str(noite["video"]), t)
        return f'{_icone(url)} [{_minutos(t)}]({url}){{:target="_blank"}} | {nome}'
    return nome


def _faixa_alinhamento(item: dict, noite: dict, ctx: Contexto) -> str:
    """Nome da música e acesso à gravação são dois destinos independentes."""
    nomes = []
    for slug in musicas_de(item):
        titulo = ctx.titulo_musica(slug)
        nomes.append(f'<a href="{escape(ctx.url(f"musicas/{slug}/index.md"), quote=True)}">{escape(titulo)}</a>' if titulo else escape(slug))
    nome = " + ".join(nomes) or escape(str(item.get("titulo") or "?"))
    nota = f'<small>{escape(str(item["nota"]))}</small>' if item.get("nota") else ""
    gravacao = ""
    url = str(item.get("url") or "")
    rotulo = "Spotify" if "spotify" in url else "Vídeo"
    if not url and item.get("t") is not None and noite.get("video"):
        t = int(item["t"])
        url = _url_video(str(noite["video"]), t)
        rotulo = _minutos(t)
    if url:
        nome_audio = " + ".join(ctx.titulo_musica(slug) or slug for slug in musicas_de(item)) or str(item.get("titulo") or "gravação")
        gravacao = (f'<a class="festival-faixa__ouvir" href="{escape(url, quote=True)}" target="_blank" rel="noopener" '
                    f'aria-label="Ouvir {escape(nome_audio, quote=True)} ({escape(rotulo, quote=True)})"><span aria-hidden="true">▶</span> {escape(rotulo)}</a>')
    return f'<li><div class="festival-faixa__nome">{nome}{nota}</div>{gravacao}</li>'


def corpo_festival(f: Festival, ctx: Contexto, cartaz: str = "") -> str:
    """Página de arquivo: cartaz, contexto, prémios e registo de cada actuação."""
    from markdown.extensions.toc import slugify

    d = f.dados
    linhas = []

    def linha(rotulo: str, valor: str) -> None:
        linhas.append(f"<div><dt>{rotulo}</dt><dd>{valor}</dd></div>")

    if d.get("datas"):
        linha("Datas", escape(str(d["datas"])))
    if d.get("cidade"):
        linha("Cidade", escape(str(d["cidade"])))
    if d.get("organizadora"):
        org = escape(str(d["organizadora"]))
        if d.get("organizadora_url"):
            org = f'<a href="{escape(str(d["organizadora_url"]), quote=True)}">{org}</a>'
        linha("Organização", org)
    if d.get("ensaiador"):
        linha("Direcção musical", escape(" e ".join(str(x) for x in d["ensaiador"])))
    if f.participacao == "extra-concurso":
        linha("Participação", f.participacao_nome)
    if d.get("formato") == "online":
        linha("Formato", "Online")

    out = ['<div class="festival-pagina" markdown="1">',
           '<div class="festival-cabecalho" markdown="1">',
           '<div class="festival-cabecalho__titulo" markdown="1">',
           f'<p class="festival-edicao">{escape(f.ano)}</p>',
           f'# {escape(f.curto)}']
    if f.nome != f.curto:
        completo = f.nome.removeprefix(f.curto).lstrip(" –—-")
        out.append(f'<p class="festival-subtitulo">{escape(completo)}</p>')
    out.append('</div>')
    if cartaz:
        out.extend(['<div class="festival-cabecalho__cartaz" markdown="1">', cartaz,
                    '<p class="festival-cartaz-nota">Ampliar cartaz</p>', '</div>'])
    out.append('<div class="festival-cabecalho__resumo" markdown="1">')
    if linhas:
        out.append('<dl class="festival-ficha">' + "".join(linhas) + '</dl>')

    premios = f.premios
    if premios is not None or f.participacao == "extra-concurso":
        out.extend(['<section class="festival-resultados" markdown="1">', "## Prémios"])
        if premios:
            itens = "".join(
                f'<li class="premio-item premio-item--{nivel_premio(p) or "normal"}">{premio_html(p)}</li>'
                for p in ordenar_premios(premios)
            )
            out.append(f'<ul class="premios">{itens}</ul>')
        elif d.get("participacao") == "extra-concurso":
            out.append("Participação extra-concurso.")
        else:
            out.append("Nenhum prémio.")
        out.append('</section>')
    if f.noites:
        out.append('<a class="festival-ver-actuacoes" href="#espectaculo">Ver actuações <span aria-hidden="true">↓</span></a>')
    out.extend(['</div>', '</div>'])

    if f.noites:
        links = "".join(f'<a href="#actuacao-{i}">{escape(str(n.get("nome") or "Actuação"))}</a>' for i, n in enumerate(f.noites, 1))
        out.append(f'<nav class="festival-programa" aria-label="Ir para a atuação"><span class="festival-programa__rotulo">Ir para a atuação</span>{links}</nav>')
    if d.get("stream"):
        links = "".join(
            f'<a href="{escape(str(v["url"]), quote=True)}">{escape(str(v.get("titulo") or "Ver transmissão"))}</a>'
            for v in d["stream"]
        )
        out.append('<div class="festival-transmissoes"><span>Transmissões completas</span>' + links + '</div>')

    if f.noites:
        out.append("## Espectáculo")
        for i, n in enumerate(f.noites, 1):
            out.append(f'<section class="festival-actuacao" id="actuacao-{i}" markdown="1">')
            titulo = str(n.get("nome") or "Actuação")
            # As âncoras antigas continuam a chegar à mesma actuação.
            if n.get("data"):
                antigo = slugify(f"[{_data(n['data'])}] {titulo}", "-")
                out.append(f'<span id="{escape(antigo, quote=True)}" class="festival-ancora"></span>')
                out.append(f'<p class="festival-actuacao__data">{escape(_data(n["data"]))}</p>')
            out.append(f"### {escape(titulo)}")
            if n.get("local"):
                out.append(f'<p class="festival-actuacao__local">{escape(str(n["local"]))}</p>')
            out.append('<div class="festival-actuacao__conteudo" markdown="1">')
            if n.get("video"):
                v = str(n["video"])
                out.extend(['<div class="festival-actuacao__video" markdown="1">',
                    f'<div class="video-youtube" data-id="{escape(v, quote=True)}">'
                    f'<a href="{_url_video(v)}">Ver o vídeo no YouTube</a></div>', '</div>'])
            if n.get("alinhamento"):
                faixas = "".join(_faixa_alinhamento(it, n, ctx) for it in n["alinhamento"])
                out.append('<div class="festival-alinhamento"><p class="festival-alinhamento__titulo">Alinhamento</p>'
                           f'<ol>{faixas}</ol></div>')
            out.append('</div>')
            if n.get("notas"):
                out.append(str(n["notas"]))
            out.append('</section>')
    out.append('</div>')
    return "\n\n".join(out)


def montar_pagina(markdown: str, f: Festival, ctx: Contexto) -> str:
    """Reaproveita o cartaz original (incluindo lightbox) e preserva as notas livres."""
    figura = re.search(r'<figure\b[^>]*class=[\"\'][^\"\']*\bcartaz\b[^\"\']*[\"\'][^>]*>.*?</figure>', markdown, re.S)
    cartaz = figura.group() if figura else ""
    if figura:
        markdown = markdown[:figura.start()] + markdown[figura.end():]
    bloco = corpo_festival(f, ctx, cartaz)
    if _H1.search(markdown):
        return _H1.sub(lambda _: bloco, markdown, count=1)
    return bloco + "\n\n" + markdown


def inserir(markdown: str, bloco: str) -> str:
    """Põe o bloco a seguir ao cartaz (ou ao título, se não houver cartaz)."""
    if not bloco:
        return markdown
    m = _FIGURA_FIM.search(markdown) or _H1.search(markdown)
    if not m:
        return bloco + "\n\n" + markdown
    return markdown[: m.end()] + "\n\n" + bloco + "\n" + markdown[m.end() :]


def pagina_festival(caminho: str) -> Optional[tuple[str, str]]:
    m = _PAGINA.match(caminho)
    return (m.group(1), m.group(2)) if m else None


# --------------------------------------------------------------- palmarés


def _premio_base(p: str) -> str:
    return re.sub(r"\s*\(.*\)\s*$", "", p).strip()


# Os prémios mais importantes: Melhor Tuna acima de tudo, depois Tuna Mais Tuna.
_NIVEL = {"Melhor Tuna": "maior", "Tuna Mais Tuna": "destaque"}


def nivel_premio(p: str) -> Optional[str]:
    """'maior' (Melhor Tuna), 'destaque' (Tuna Mais Tuna) ou None."""
    return _NIVEL.get(_premio_base(p))


def ordenar_premios(premios: list[str]) -> list[str]:
    """Melhor Tuna primeiro, depois Tuna Mais Tuna; os outros ficam pela ordem da página."""
    peso = {"maior": 0, "destaque": 1}
    return sorted(premios, key=lambda p: peso.get(nivel_premio(p) or "", 2))


def premio_html(p: str) -> str:
    """Nome do prémio, com a marca de destaque quando é um dos mais importantes."""
    nivel = nivel_premio(p)
    if not nivel:
        return escape(p)
    return f'<span class="premio premio--{nivel}">{escape(p)}</span>'


def palmares(festivais: list[Festival], ctx: Contexto, ordem: list[str], categorias: Optional[dict[str, str]] = None) -> str:
    """Contagem por categoria, conservando cada prémio e a sua designação original."""
    categorias = categorias or {}
    contagem: dict[str, list[tuple[Festival, str]]] = {}
    for f in festivais:
        for p in f.premios or []:
            base = _premio_base(p)
            contagem.setdefault(categorias.get(base, base), []).append((f, p))
    if not contagem:
        return "_Ainda sem prémios registados._"
    pos = {p: i for i, p in enumerate(ordem)}
    chaves = sorted(contagem, key=lambda p: (pos.get(p, len(pos)), p))
    total = sum(len(v) for v in contagem.values())
    premiados = {f.pagina for v in contagem.values() for f, _ in v}
    numeros = (
        '<ul class="numeros">'
        f"<li><strong>{total}</strong> prémios</li>"
        f"<li><strong>{len(premiados)}</strong> festivais premiados</li>"
        "</ul>"
    )

    def anos(fs: list[tuple[Festival, str]], categoria: str) -> str:
        # Um festival por pastilha, com o ano e o nome curto: o mesmo ano pode
        # repetir-se e, no telemóvel, o "title" (nome completo) não se vê.
        itens = "".join(
            f'<li><a href="{escape(ctx.url(f.pagina), quote=True)}" title="{escape(f.nome, quote=True)}">'
            f'<span class="palmares-anos__ano">{f.ano}</span> '
            f'<span class="palmares-anos__nome">{escape(f.curto)}</span>'
            + (f'<small class="palmares-anos__premio">{escape(p)}</small>' if p != categoria else '')
            + '</a></li>'
            for f, p in sorted(fs, key=lambda x: (x[0].ano, _primeira_data(x[0])))
        )
        return f'<ul class="palmares-anos">{itens}</ul>'

    def vezes(n: int) -> str:
        return f'<span class="palmares-vezes"><strong>{n}</strong> {"vez" if n == 1 else "vezes"}</span>'

    # Os dois prémios mais importantes em cartões no topo; os outros numa lista.
    principais = [p for p in chaves if nivel_premio(p)]
    outros = [p for p in chaves if not nivel_premio(p)]
    tabela = [numeros]
    if principais:
        tabela.append('<div class="palmares-destaques">')
        for p in principais:
            tabela.append(
                f'<section class="palmares-cartao palmares-cartao--{nivel_premio(p)}">'
                f'<header class="palmares-cartao__topo">{premio_html(p)}{vezes(len(contagem[p]))}</header>'
                f"{anos(contagem[p], p)}</section>"
            )
        tabela.append("</div>")
    if outros:
        tabela.append('<div class="palmares-lista">')
        for p in outros:
            tabela.append(
                '<section class="palmares-linha">'
                f'<header class="palmares-linha__topo"><span class="palmares-linha__nome">{escape(p)}</span>'
                f"{vezes(len(contagem[p]))}</header>"
                f"{anos(contagem[p], p)}</section>"
            )
        tabela.append("</div>")

    por_ano: dict[str, list[Festival]] = {}
    for f in festivais:
        if f.premios:
            por_ano.setdefault(f.ano, []).append(f)
    # Por ano, recolhido por década (a mais recente aberta): é consulta ocasional.
    decadas: dict[str, list[str]] = {}
    for ano in sorted(por_ano, reverse=True):
        itens = "\n".join(
            f"- [{f.curto}]({ctx.url(f.pagina)}): " + ", ".join(premio_html(p) for p in ordenar_premios(f.premios or []))
            for f in por_ano[ano]
        )
        decadas.setdefault(ano[:3] + "0", []).append(f"**{ano}**\n\n{itens}")
    blocos = []
    for i, (d, anos_d) in enumerate(decadas.items()):
        n = sum(len(f.premios or []) for a in por_ano for f in por_ano[a] if a[:3] + "0" == d)
        blocos.append(
            f'<details class="recolhida" markdown{" open" if i == 0 else ""}>'
            f"<summary>Anos {d[2:]} · {n} prémios</summary>\n\n" + "\n\n".join(anos_d) + "\n\n</details>"
        )
    return "\n".join(tabela) + "\n\n## Por ano\n\n" + "\n\n".join(blocos) + "\n"


def tabela(festivais: list[Festival], ctx: Contexto, miniatura: Optional[Callable[[Festival], Optional[str]]] = None) -> str:
    """Todos os festivais, com filtro (o mesmo do índice de músicas): uma linha
    por festival, com o cartaz, o nome e os prémios em pastilhas.

    ``miniatura`` dá o endereço da miniatura do cartaz de um festival (ou None);
    sem cartaz, a linha mostra um rectângulo com o ano.
    """
    linhas = []
    for f in festivais:
        src = miniatura(f) if miniatura else None
        if src:
            cartaz = (
                f'<img class="indice-festivais__cartaz sem-lightbox" src="{escape(src, quote=True)}" alt="" '
                'loading="lazy" decoding="async" width="44" height="62">'
            )
        else:
            cartaz = f'<span class="indice-festivais__cartaz indice-festivais__cartaz--sem" aria-hidden="true">{f.ano[2:]}</span>'

        premios = f.premios
        if premios:
            txt_premios = ", ".join(premios)
        elif f.dados.get("participacao") == "extra-concurso":
            txt_premios = "Extra-concurso"
        elif premios == []:
            txt_premios = "—"
        else:
            txt_premios = ""
        cidade = str(f.dados.get("cidade") or "")
        procura = " ".join(slugificar(x).replace("-", " ") for x in [f.ano, f.nome, cidade, txt_premios])
        sub = " · ".join(x for x in [f.ano, cidade.split(",")[0].strip()] if x)
        if premios:
            pastilhas = "".join(
                f'<li>{premio_html(p)}</li>' if nivel_premio(p) else f'<li><span class="premio-pastilha">{escape(p)}</span></li>'
                for p in ordenar_premios(premios)
            )
            celula = f'<ul class="lista-festivais__premios" aria-label="Prémios">{pastilhas}</ul>'
        elif txt_premios:
            celula = f'<p class="lista-festivais__sem">{escape(txt_premios)}</p>'
        else:
            celula = ""
        linhas.append(
            f'<li class="lista-festivais__item" data-procura="{escape(procura, quote=True)}" data-estado="{f.ano[:3]}0">'
            f'<a class="indice-festivais__linha" href="{escape(ctx.url(f.pagina), quote=True)}" title="{escape(f.nome, quote=True)}">'
            f'{cartaz}<span><span class="indice-festivais__nome">{escape(f.curto)}</span>'
            f'<small class="indice-festivais__onde">{escape(sub)}</small></span></a>'
            f"{celula}</li>"
        )
    filtro = (
        '<div class="filtro-musicas">'
        '<input type="search" class="filtro-musicas__texto" placeholder="Ano, festival, cidade ou prémio" '
        'aria-label="Procurar festivais" autocomplete="off">'
        '<div class="filtro-musicas__estados" role="group" aria-label="Década">'
        f'<button type="button" data-estado="" aria-pressed="true">Todos<small>{len(festivais)}</small></button>'
        + "".join(
            f'<button type="button" data-estado="{d}" aria-pressed="false">Anos {d[2:]}'
            f"<small>{sum(1 for f in festivais if f.ano[:3] + '0' == d)}</small></button>"
            for d in sorted({f.ano[:3] + "0" for f in festivais}, reverse=True)
        )
        + "</div>"
        '<p class="filtro-musicas__vazio" hidden>Nenhum festival encontrado. '
        "Experimenta outra palavra ou apaga o filtro.</p></div>"
    )
    return (
        f"\n{filtro}\n"
        '<ul class="lista-festivais">\n'
        + "\n".join(linhas)
        + "\n</ul>\n"
    )


def anos_em_palco(slug: str, festivais: list[Festival]) -> list[int]:
    """O ano de cada actuação da música em festivais (um por actuação, pela ordem dos festivais)."""
    return [
        int(f.ano)
        for f in festivais
        for n in f.noites
        for it in n.get("alinhamento") or []
        if slug in musicas_de(it)
    ]


def onde_tocamos(slug: str, festivais: list[Festival], ctx: Contexto) -> str:
    """Lista de festivais em que a música foi tocada (vazio se nenhum)."""
    linhas = []
    for f in festivais:
        for n in f.noites:
            for it in n.get("alinhamento") or []:
                if slug not in musicas_de(it):
                    continue
                noite = str(n.get("nome") or "")
                video = ""
                if it.get("url"):
                    video = f' — [{"Spotify" if "spotify" in str(it["url"]) else "vídeo"}]({it["url"]}){{:target="_blank"}}'
                elif n.get("video"):
                    t = it.get("t")
                    video = f' — [vídeo{" em " + _minutos(int(t)) if t else ""}]({_url_video(str(n["video"]), t)}){{:target="_blank"}}'
                linhas.append(f"- {f.ano} · [{f.curto}]({ctx.url(f.pagina)}) · {noite}{video}")
    if not linhas:
        return ""
    lista = "\n".join(linhas)
    # consulta ocasional: fica sempre recolhida, para não alongar a página
    resumo = f'{len(linhas)} {"actuação" if len(linhas) == 1 else "actuações"}'
    lista = f'<details class="recolhida" markdown><summary>{resumo}</summary>\n\n{lista}\n\n</details>'
    return "## Onde a tocámos\n\n" + lista + "\n"


# ------------------------------------------------------------------ avisos


def avisos(festivais: list[Festival], musicas: set[str], premios: set[str]) -> list[str]:
    """Problemas nos dados (não param o build)."""
    out = []
    for f in festivais:
        onde = f.pagina
        if not f.dados:
            out.append(f"{onde}: sem bloco 'festival:' no topo")
            continue
        if not f.dados.get("datas"):
            out.append(f"{onde}: sem datas")
        else:
            anos = set(re.findall(r"\b(?:19|20)\d\d\b", str(f.dados["datas"])))
            if anos and f.ano not in anos:
                out.append(f"{onde}: datas '{f.dados['datas']}' não são de {f.ano}")
        for n in f.noites:
            d = n.get("data")
            if d and str(d)[:4] != f.ano:
                out.append(f"{onde}: noite '{n.get('nome')}' com data de outro ano ({d})")
            for it in n.get("alinhamento") or []:
                for s in musicas_de(it):
                    if s not in musicas:
                        out.append(f"{onde}: música '{s}' não está no catálogo")
        for p in f.premios or []:
            if _premio_base(p) not in premios:
                out.append(f"{onde}: prémio '{p}' fora de catalogo/premios.yaml")
        if f.participacao not in {"a-concurso", "extra-concurso"}:
            out.append(f"{onde}: participação inválida: '{f.participacao}'")
        # notas de quem mantém (o ano deduzido, um prémio a confirmar): só no log
        confirmar = f.dados.get("por_confirmar") or []
        for nota in [confirmar] if isinstance(confirmar, str) else confirmar:
            out.append(f"{onde}: por confirmar: {nota}")
    return out


def resumo_do_ano(ano: str, festivais: list[Festival], ctx: Contexto) -> str:
    """Resumo de um ano: quantos festivais, os prémios e as músicas tocadas (HTML)."""
    do_ano = [f for f in festivais if f.ano == ano]
    if not do_ano:
        return ""
    premios = [p for f in do_ano for p in (f.premios or [])]
    slugs: list[str] = []
    for f in do_ano:
        for n in f.noites:
            for it in n.get("alinhamento") or []:
                for s in musicas_de(it):
                    if s not in slugs and ctx.titulo_musica(s):
                        slugs.append(s)
    n = len(do_ano)
    numeros = [f"<li><strong>{n}</strong> {'festival' if n == 1 else 'festivais'}</li>"]
    if premios:
        numeros.append(f"<li><strong>{len(premios)}</strong> {'prémio' if len(premios) == 1 else 'prémios'}</li>")
    if slugs:
        numeros.append(f"<li><strong>{len(slugs)}</strong> {'música tocada' if len(slugs) == 1 else 'músicas tocadas'}</li>")
    html = f'<ul class="numeros">{"".join(numeros)}</ul>'
    if slugs:
        itens = "".join(
            f'<li><a href="{escape(ctx.url(f"musicas/{s}/index.md"), quote=True)}">{escape(ctx.titulo_musica(s) or s)}</a></li>'
            for s in slugs
        )
        html += f'<section class="tocadas"><h2>Músicas tocadas em {ano}</h2><ul>{itens}</ul></section>'
    return html + "\n"
