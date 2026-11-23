"""Discografia: os álbuns da Tuna no Spotify, a partir de ``catalogo/discografia.yaml``.

Serve a página Discografia (um cartão do Spotify por álbum e a lista das
faixas) e as páginas das músicas (o cartão da gravação mais recente, se a
página ainda não tiver um, e a lista dos álbuns onde a música aparece).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml

from .navegacao import sem_acentos

_ID = re.compile(r"^[A-Za-z0-9]{10,}$")


@dataclass
class Faixa:
    titulo: str
    spotify: str
    duracao: str = ""
    slug: str = ""


@dataclass
class Album:
    titulo: str
    ano: int
    spotify: str
    faixas: list[Faixa] = field(default_factory=list)
    formato: str = ""
    ficha: dict[str, str] = field(default_factory=dict)


def carregar(caminho: Path) -> list[Album]:
    """Os álbuns, do mais recente para o mais antigo."""
    if not caminho.exists():
        return []
    d = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    albuns = []
    for a in d.get("albuns") or []:
        faixas = [Faixa(**{k: str(v) for k, v in f.items()}) for f in a.get("faixas") or []]
        for x in [a["spotify"], *(f.spotify for f in faixas)]:
            if not _ID.match(str(x)):
                raise ValueError(f"discografia: identificador do Spotify inválido: {x!r}")
        albuns.append(Album(
            str(a["titulo"]), int(a["ano"]), str(a["spotify"]), faixas,
            formato=str(a.get("formato") or ""),
            ficha={str(k): str(v) for k, v in (a.get("ficha") or {}).items()},
        ))
    return sorted(albuns, key=lambda a: -a.ano)


def cartao(tipo: str, ident: str, titulo: str | None = None) -> str:
    """O cartão do Spotify (o leitor só carrega quando se carrega em ouvir)."""
    attr = f' data-titulo="{escape(titulo, quote=True)}"' if titulo else ""
    return (
        f'<div class="spotify" data-tipo="{tipo}" data-id="{ident}"{attr}>'
        f'<a href="https://open.spotify.com/{tipo}/{ident}">Ouvir no Spotify</a></div>\n'
    )


def pagina(albuns: list[Album], raiz: str = "") -> str:
    partes = []
    for a in albuns:
        linhas = []
        for f in a.faixas:
            nome = escape(f.titulo)
            if f.slug:
                nome = f'<a href="{raiz}/musicas/{f.slug}/">{nome}</a>'
            linhas.append(f'<li><span class="discografia__faixa">{nome}</span>'
                          f'<span class="discografia__duracao">{escape(f.duracao)}</span></li>')
        ficha = ""
        if a.formato or a.ficha:
            linhas_ficha = ([f"<tr><th>Formato</th><td>{escape(a.formato)}</td></tr>"] if a.formato else []) + [
                f"<tr><th>{escape(k)}</th><td>{escape(v)}</td></tr>" for k, v in a.ficha.items()
            ]
            ficha = f'<table class="ficha">{"".join(linhas_ficha)}</table>\n\n'
        partes.append(
            f"## {a.titulo} ({a.ano})\n\n"
            + ficha
            + cartao("album", a.spotify, a.titulo)
            + f'\n<ol class="discografia">{"".join(linhas)}</ol>\n'
        )
    return "\n".join(partes)


def gravacoes(albuns: list[Album], slug: str) -> list[tuple[Album, Faixa]]:
    """Onde a música foi gravada, do álbum mais recente para o mais antigo."""
    return [(a, f) for a in albuns for f in a.faixas if f.slug == slug]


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


_DEPOIS_DA_CAPA = re.compile(r'^(<ul class="musica-capa__pilulas">.*</ul>|<div class="musica-capa__fim"></div>)\n', re.M)


def com_leitor(markdown: str, albuns: list[Album], slug: str) -> str:
    """Põe o cartão da gravação mais recente logo a seguir à capa, se a página não tiver um."""
    g = gravacoes(albuns, slug)
    if not g or 'class="spotify"' in markdown:
        return markdown
    bloco = "\n" + cartao("track", g[0][1].spotify)
    m = _DEPOIS_DA_CAPA.search(markdown)
    if m:
        return markdown[: m.end()] + bloco + markdown[m.end() :]
    m = re.search(r"^# .*\n", markdown, re.M)
    if m:
        return markdown[: m.end()] + bloco + markdown[m.end() :]
    return bloco + markdown
