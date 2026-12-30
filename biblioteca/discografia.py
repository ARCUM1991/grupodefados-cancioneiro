"""Discografia: os álbuns da Tuna no Spotify, a partir de ``catalogo/discografia.yaml``.

Serve a página Discografia (a faixa vermelha com as capas, um cartão por
álbum e a lista das faixas, com o tipo, o tom e os BPM de cada uma) e as
páginas das músicas (o cartão da gravação mais recente, se a página ainda não
tiver um, e a lista dos álbuns onde a música aparece).

Um disco ainda por sair (``estado: producao``) aparece em primeiro lugar, sem
ano, leitor nem faixas, e não conta para os números.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml

from .catalogo import CLASSIFICACOES, Musica
from .navegacao import sem_acentos
from .render import CLASSIFICACAO_NOME

_ID = re.compile(r"^[A-Za-z0-9]{10,}$")
_BPM = re.compile(r"^\d{2,3}$")
SEM_TIPO = "Sem tipo"  # o mesmo nome da página Músicas (lista_musicas.py)


@dataclass
class Faixa:
    titulo: str
    spotify: str
    duracao: str = ""
    slug: str = ""
    audio: str = ""
    bpm: str = ""  # o andamento desta gravação; vazio enquanto não se souber


@dataclass
class Album:
    titulo: str
    ano: int
    spotify: str
    faixas: list[Faixa] = field(default_factory=list)
    formato: str = ""
    ficha: dict[str, str] = field(default_factory=dict)
    capa: str = ""  # a capa do álbum, dentro de docs/_assets/images/ (ex.: discografia/essencia-2014.webp)
    curto: str = ""  # o nome no índice das capas, quando o título é comprido
    em_producao: bool = False  # ainda por sair: sem ano, Spotify nem faixas

    @property
    def ancora(self) -> str:
        nome = re.sub(r"[^a-z0-9]+", "-", sem_acentos(self.titulo)).strip("-") or "album"
        return f"{nome}-{self.ano}" if self.ano else nome


def carregar(caminho: Path) -> list[Album]:
    """Os álbuns: primeiro o que está em produção, depois do mais recente para o mais antigo."""
    if not caminho.exists():
        return []
    d = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    albuns = []
    for a in d.get("albuns") or []:
        producao = str(a.get("estado") or "") == "producao"
        faixas = [Faixa(**{k: str(v) for k, v in f.items()}) for f in a.get("faixas") or []]
        if not producao:
            for x in [a["spotify"], *(f.spotify for f in faixas)]:
                if not _ID.match(str(x)):
                    raise ValueError(f"discografia: identificador do Spotify inválido: {x!r}")
        for f in faixas:
            if f.bpm and not _BPM.match(f.bpm):
                raise ValueError(f"discografia: bpm inválido em «{f.titulo}»: {f.bpm!r} (só o número, ex.: 160)")
        albuns.append(Album(
            str(a["titulo"]), int(a.get("ano") or 0) if producao else int(a["ano"]), str(a.get("spotify") or ""), faixas,
            formato=str(a.get("formato") or ""),
            capa=str(a.get("capa") or ""),
            ficha={str(k): str(v) for k, v in (a.get("ficha") or {}).items()},
            curto=str(a.get("curto") or ""),
            em_producao=producao,
        ))
    return sorted(albuns, key=lambda a: (not a.em_producao, -a.ano))


def cartao(tipo: str, ident: str, titulo: str | None = None, rotulo: str | None = None) -> str:
    """O cartão do Spotify (o leitor só carrega quando se carrega em ouvir)."""
    attr = f' data-titulo="{escape(titulo, quote=True)}"' if titulo else ""
    attr += f' data-rotulo="{escape(rotulo, quote=True)}"' if rotulo else ""
    return (
        f'<div class="spotify" data-tipo="{tipo}" data-id="{ident}"{attr}>'
        f'<a href="https://open.spotify.com/{tipo}/{ident}">Ouvir no Spotify</a></div>\n'
    )


def duracao_total(faixas: list[Faixa]) -> str:
    """«42 min» ou «1 h 54 min», a soma das durações («m:ss») arredondada ao minuto."""
    segundos = 0
    for f in faixas:
        m = re.fullmatch(r"(\d+):(\d{2})", f.duracao)
        if m:
            segundos += int(m.group(1)) * 60 + int(m.group(2))
    if not segundos:
        return ""
    horas, minutos = divmod(round(segundos / 60), 60)
    return " ".join(x for x in [f"{horas} h" if horas else "", f"{minutos} min" if minutos else ""] if x)


def _capa(album: Album, raiz: str) -> str:
    return escape(f"{raiz}/_assets/images/{album.capa}", quote=True)


def _indice(albuns: list[Album], raiz: str) -> str:
    itens = []
    for a in albuns:
        if a.capa:
            imagem = f'<img class="sem-lightbox" src="{_capa(a, raiz)}" alt="" width="192" height="192">'
        else:
            imagem = f'<span class="disco__indice-vazio" aria-hidden="true">{"+" if a.em_producao else ""}</span>'
        quando = "A seguir" if a.em_producao else str(a.ano)
        resto = "Em produção" if a.em_producao else escape(a.formato)
        itens.append(
            f'<a href="#{a.ancora}">{imagem}<span class="disco__indice-ano">{quando}</span>'
            f'<span class="disco__indice-nome">{escape(a.curto or a.titulo)}</span>'
            + (f'<span class="disco__indice-nome">{resto}</span>' if resto else "")
            + "</a>"
        )
    return f'<nav class="disco__indice" aria-label="Álbuns">{"".join(itens)}</nav>'


def _faixa(n: int, f: Faixa, raiz: str, info: dict[str, tuple[str, str]]) -> str:
    tipo, tom = info.get(f.slug, ("", "")) if f.slug else ("", "")
    cor = '<span class="disco__cor" aria-hidden="true"></span>' if tipo else ""
    corpo = (
        f'<span class="disco__n">{n}</span>{cor}'
        f'<span class="disco__faixa">{escape(f.titulo)}</span>'
        + (f'<span class="disco__tom">{escape(tom)}</span>' if tom else "")
        + (f'<span class="disco__bpm">{escape(f.bpm)} <small>bpm</small></span>' if f.bpm else "")
        + (f'<span class="disco__duracao">{escape(f.duracao)}</span>' if f.duracao else "")
    )
    attrs = f'class="disco__linha" data-tipo="{tipo or "sem"}"'
    if f.slug and (f.slug in info or f.audio):
        return f'<li><a {attrs} href="{raiz}/musicas/{f.slug}/">{corpo}</a></li>'
    return f"<li><div {attrs}>{corpo}</div></li>"


def _album(a: Album, raiz: str, info: dict[str, tuple[str, str]]) -> str:
    if a.em_producao:
        return (
            f'<section class="disco__album disco__album--producao" id="{a.ancora}">'
            '<div class="disco__topo"><span class="disco__capa disco__capa--vazia" aria-hidden="true">Capa por revelar</span>'
            '<div class="disco__ident"><span class="disco__estado">Em produção</span>'
            f'<h2 class="disco__nome-album">{escape(a.titulo)}</h2>'
            '<p class="disco__meta">A Tuna está a gravar um novo disco. O título, a capa e o alinhamento '
            "aparecem aqui quando forem anunciados.</p></div></div></section>"
        )
    n = len(a.faixas)
    meta = " · ".join(x for x in [escape(a.formato), f"{n} {'faixa' if n == 1 else 'faixas'}", duracao_total(a.faixas)] if x)
    capa = (
        f'<img class="disco__capa sem-lightbox" src="{_capa(a, raiz)}" alt="Capa de {escape(a.titulo, quote=True)}" '
        'width="192" height="192">' if a.capa else ""
    )
    creditos = " · ".join(f"{escape(k)}: {escape(v)}" for k, v in a.ficha.items())
    return (
        f'<section class="disco__album" id="{a.ancora}">'
        f'<div class="disco__topo">{capa}<div class="disco__ident">'
        f'<span class="disco__ano" aria-hidden="true">{a.ano}</span>'
        f'<h2 class="disco__nome-album">{escape(a.titulo)} <span class="md-visually-hidden">({a.ano})</span></h2>'
        f'<p class="disco__meta">{meta}</p></div></div>'
        + cartao("album", a.spotify, a.titulo, "Ouvir o álbum").strip()
        + (f'<p class="disco__creditos">{creditos}</p>' if creditos else "")
        + f'<ol class="disco__faixas">{"".join(_faixa(i, f, raiz, info) for i, f in enumerate(a.faixas, 1))}</ol>'
        "</section>"
    )


def _legenda(albuns: list[Album], info: dict[str, tuple[str, str]]) -> str:
    faixas = [f for a in albuns for f in a.faixas]
    if not faixas:
        return ""
    tipos = {(info.get(f.slug, ("", ""))[0] if f.slug else "") or "sem" for f in faixas}
    nomes = [(k, CLASSIFICACAO_NOME.get(k, k)) for k in CLASSIFICACOES if k in tipos]
    if nomes and "sem" in tipos:
        nomes.append(("sem", SEM_TIPO))
    dados = []
    if any(f.slug and info.get(f.slug, ("", ""))[1] for f in faixas):
        dados.append("o tom")
    if any(f.bpm for f in faixas):
        dados.append("os BPM da gravação")
    if any(f.duracao for f in faixas):
        dados.append("a duração")
    if not nomes and not dados:
        return ""
    direita = ", ".join(dados)
    if len(dados) > 1:
        direita = ", ".join(dados[:-1]) + " e " + dados[-1]
    return (
        '<p class="disco__legenda">'
        + "".join(f'<span data-tipo="{k}"><span class="disco__cor" aria-hidden="true"></span>{escape(n)}</span>' for k, n in nomes)
        + (f"<span>À direita, {direita}.</span>" if direita else "")
        + "</p>"
    )


def pagina(albuns: list[Album], raiz: str = "", info: dict[str, tuple[str, str]] | None = None) -> str:
    """A página inteira. ``info``: por slug de música com página, o tipo e o tom."""
    info = info or {}
    lancados = [a for a in albuns if not a.em_producao]
    anos = sorted({a.ano for a in lancados})
    numeros = (
        f"<div><dt>Álbuns</dt><dd>{len(lancados)}</dd></div>"
        f"<div><dt>Faixas</dt><dd>{sum(len(a.faixas) for a in lancados)}</dd></div>"
    )
    if len(anos) == 1:
        numeros += f"<div><dt>Ano</dt><dd>{anos[0]}</dd></div>"
    elif anos:
        numeros += f"<div><dt>Anos</dt><dd>{anos[0]}–{anos[-1]}</dd></div>"
    return (
        '\n<div class="disco">'
        '<div class="disco__banda"><div class="disco__cabeca">'
        # o título da página vem da navegação (mkdocs.yml): o h1 pode viver aqui dentro
        '<p class="disco__sobre">O que a Tuna gravou</p><h1 class="disco__titulo">Discografia</h1>'
        f'<dl class="disco__numeros">{numeros}</dl></div>'
        + _indice(albuns, raiz)
        + "</div>"
        + _legenda(albuns, info)
        + "".join(_album(a, raiz, info) for a in albuns)
        + "</div>\n"
    )


def gravacoes(albuns: list[Album], slug: str) -> list[tuple[Album, Faixa]]:
    """Onde a música foi gravada, do álbum mais recente para o mais antigo."""
    return [(a, f) for a in albuns if not a.em_producao for f in a.faixas if f.slug == slug]


def chave_procura(musica: Musica, albuns: list[Album]) -> str:
    """Um único resultado por ficha, mesmo quando o CD usa outro título."""
    titulos = [musica.titulo, *musica.nomes_alternativos]
    titulos.extend(faixa.titulo for _, faixa in gravacoes(albuns, musica.slug))
    return sem_acentos(" ".join([*dict.fromkeys(titulos), *musica.ficha.values()]))


def seccao(albuns: list[Album], slug: str, raiz: str = "", nomes: tuple[str, ...] | list[str] = ()) -> str:
    """'## Gravações' da música. Quando a faixa tem o nome da música (``nomes``:
    o título e os outros nomes), mostra-se só o álbum e o ano; o nome da faixa
    fica quando é outro ("Essência (RMz remix)")."""
    g = gravacoes(albuns, slug)
    if not g:
        return ""
    iguais = {sem_acentos(n) for n in nomes if n}

    def item(a: Album, f) -> str:
        album = f"{escape(a.titulo)} ({a.ano})"
        url = f"https://open.spotify.com/track/{f.spotify}"
        if sem_acentos(f.titulo) in iguais:
            return f'<li><a href="{url}">{album}</a></li>'
        return f'<li><a href="{url}">{escape(f.titulo)}</a> — {album}</li>'

    itens = "".join(item(a, f) for a, f in g)
    return (
        "## Gravações {#gravacoes}\n\n"
        f'<ul class="gravacoes">{itens}</ul>\n\n'
        f'<p><a href="{raiz}/discografia/">Toda a discografia</a></p>\n'
    )


def sem_cartao_da_faixa(markdown: str, spotify_id: str) -> str:
    """Tira o cartão do Spotify escrito à mão para esta faixa: a capa da música já
    a deixa ouvir, e dois leitores da mesma gravação na página não fazem sentido."""
    if not spotify_id:
        return markdown
    cartao = re.compile(
        r'^<div class="spotify" data-tipo="track" data-id="' + re.escape(spotify_id) + r'".*</div>\n\n?', re.M
    )
    return cartao.sub("", markdown)
