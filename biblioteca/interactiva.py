"""Partitura interactiva: a partitura toda a tocar no browser, numa página só dela.

Cada instrumento é uma pista: vê-se a dele (ou todas), ouve-se sozinho, em
conjunto ou sem ele, e as cordas trocam entre partitura e tablatura. Quem
desenha e toca é o alphaTab (``docs/_assets/vendor/``), arrancado pelo
``partitura.js``; daqui saem a página e a ligação na página da música.

Liga-se numa música com ``partitura_interactiva: <caminho>`` no catálogo, a
apontar para um dos ficheiros dela em MusicXML ou Guitar Pro (um ``.mscz``
exporta-se para MusicXML no MuseScore: Ficheiro › Exportar). A página
(``musicas/<música>/partitura/``) não existe em ``docs/``: é gerada no build
pelo ``hooks/partituras_interactivas.py``.
"""

from __future__ import annotations

import posixpath
from html import escape

from .catalogo import Catalogo, Ficheiro, Musica
from .urls import url_ficheiro

TITULO = "Partitura interactiva"
ANCORA = "tocar"


def ficheiro(cat: Catalogo, slug: str) -> Ficheiro | None:
    m = cat.musicas.get(slug)
    if m is None or not m.partitura_interactiva:
        return None
    return next((f for f in m.ficheiros if f.caminho == m.partitura_interactiva), None)


def src_pagina(m: Musica) -> str:
    """Onde fica a página gerada, ao lado da página da música: 'musicas/bacchanalia/partitura.md'."""
    return posixpath.join(posixpath.dirname(m.pagina), "partitura.md")


def pagina(cat: Catalogo, slug: str) -> str:
    """O markdown da página da partitura interactiva (o leitor ocupa a página toda)."""
    f = ficheiro(cat, slug)
    if f is None:
        return ""
    m = cat.musicas[slug]
    url = escape(url_ficheiro(cat.config, f.caminho), quote=True)
    titulo = escape(m.titulo)
    # O título em YAML entre aspas: um título com ':' ou aspas não parte o cabeçalho.
    titulo_yaml = m.titulo.replace("\\", "\\\\").replace('"', '\\"')
    return (
        "---\n"
        f'title: "{titulo_yaml} · {TITULO}"\n'
        f'description: "{titulo_yaml}: a partitura de cada instrumento, para ouvir sozinho ou em conjunto, '
        'com tablatura nas cordas."\n'
        "hide: [navigation, toc, path, footer]\n"
        "search:\n  exclude: true\n"
        "---\n\n"
        '<div class="partitura-pagina">\n'
        '<header class="pp__topo">'
        '<a class="pp__voltar" href="../" title="Voltar à página da música">Música</a>'
        f'<h1 class="pp__titulo">{titulo} <span>{TITULO.lower()}</span></h1>'
        "</header>\n"
        f'<div class="partitura-interactiva" data-ficheiro="{url}" data-titulo="{escape(m.titulo, quote=True)}">'
        '<p class="partitura-interactiva__aviso">A carregar a partitura… Precisa de JavaScript; '
        f'sem ele, <a href="{url}" download>descarrega o {escape(f.extensao.upper())}</a> '
        "e abre-o no MuseScore.</p></div>\n"
        "</div>\n"
    )


def seccao(cat: Catalogo, slug: str) -> str:
    """Na página da música: '## Partitura interactiva' com a ligação para a página dela."""
    if ficheiro(cat, slug) is None:
        return ""
    return (
        f"## {TITULO} {{#{ANCORA}}}\n\n"
        '<a class="pp__cartao" href="partitura/">'
        '<span class="pp__cartao-titulo">Abrir a partitura interactiva</span>'
        '<span class="pp__cartao-texto">A partitura de cada instrumento, a tocar: ouve o teu sozinho, com os '
        "outros ou toca por cima deles; abranda, repete um trecho e, nas cordas, passa para tablatura.</span>"
        "</a>\n\n"
    )
