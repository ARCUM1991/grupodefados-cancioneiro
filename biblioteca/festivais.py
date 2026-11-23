"""Índice visual dos festivais: as listas de festivais passam a grelha de cartazes.

As páginas de índice (``actuacoes/festivais/index.md`` e ``…/<ano>/index.md``)
continuam a ser escritas à mão, com uma linha por festival:

    #### [XVI Ciclone - Festival Internacional … (2024)](./xvi-ciclone.md)

Na construção do site, cada sequência dessas linhas é trocada por uma grelha
com o cartaz (ou, sem cartaz, o nome sobre a capa preta) e o nome curto. A
ordem é a da lista; quem escreve não precisa de saber nada disto.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Optional

PAGINA_INDICE = re.compile(r"^actuacoes/festivais/(?:\d{4}/)?index\.md$")
_LINHA = re.compile(r"^#{3,4}\s*\[(?P<titulo>[^\]]+)\]\((?P<alvo>[^)\s]+\.md)\)\s*$")
_ANO = re.compile(r"^\s*-\s*\[(?P<ano>\d{4})\]\((?P<alvo>[^)\s]+index\.md)\)\s*$")
_CARTAZ = re.compile(r"\{\{\s*image_poster_dir\s*\}\}/(?P<caminho>[^)\s]+)")


@dataclass
class Festival:
    titulo: str
    curto: str
    ano: str
    url: str
    cartaz: Optional[str]  # caminho relativo a _assets/images/posters


def nome_curto(titulo: str) -> tuple[str, str]:
    """'XVI Ciclone - Festival … (2024)' -> ('XVI Ciclone', '2024')."""
    ano = ""
    m = re.search(r"\((\d{4})\)\s*$", titulo)
    if m:
        ano = m.group(1)
        titulo = titulo[: m.start()].strip()
    partes = re.split(r"\s+[-–—]\s+", titulo)
    curto = partes[0].strip()
    # "XXVI - Festa Ibérica": o número sozinho não chega (como em Festival.curto)
    if len(partes) > 1 and re.fullmatch(r"[IVXLC]+|\d+º?", curto):
        curto = f"{curto} {partes[1].strip()}"
    return curto or titulo, ano


def url_de(alvo: str) -> str:
    """'./xvi-ciclone.md' -> 'xvi-ciclone/'; './2023/index.md' -> '2023/'."""
    alvo = alvo[2:] if alvo.startswith("./") else alvo
    sem = alvo[: -len(".md")]
    if sem == "index" or sem.endswith("/index"):
        sem = sem[: -len("index")]
    else:
        sem += "/"
    return sem


def cartaz_de(ficheiro: Path) -> Optional[str]:
    try:
        texto = ficheiro.read_text(encoding="utf-8")
    except OSError:
        return None
    m = _CARTAZ.search(texto)
    return m.group("caminho") if m else None


def _miniatura(docs: Path, cartaz: str) -> str:
    """Usa a miniatura se existir (tools/miniaturas_cartazes.sh); senão o original."""
    base = posixpath.splitext(cartaz)[0] + ".jpg"
    if (docs / "_assets/images/posters/miniaturas" / base).exists():
        return f"_assets/images/posters/miniaturas/{base}"
    return f"_assets/images/posters/{cartaz}"


def _cartao(f: Festival, docs: Path, raiz: str) -> str:
    titulo = escape(f.titulo, quote=True)
    if f.cartaz:
        src = escape(f"{raiz}/{_miniatura(docs, f.cartaz)}", quote=True)
        # sem-lightbox: a imagem já está dentro de uma ligação para o festival
        capa = (
            f'<img class="sem-lightbox" src="{src}" alt="" loading="lazy" '
            'decoding="async" width="360" height="508">'
        )
    else:
        # sem cartaz: o ano, grande, sobre a capa preta (o nome já vem por baixo)
        # sem cartaz: o nome do festival no lugar da imagem (em vez de mosaicos iguais)
        capa = f'<span class="cartazes__sem" aria-hidden="true">{escape(f.curto)}</span>'
    ano = f'<span class="cartazes__ano">{escape(f.ano)}</span>' if f.ano else ""
    return (
        f'<li><a href="{escape(f.url, quote=True)}" title="{titulo}">'
        f'<span class="cartazes__capa">{capa}</span>'
        f'<span class="cartazes__nome">{escape(f.curto)}</span>{ano}</a></li>'
    )


def transformar(markdown: str, pagina: str, docs: Path, raiz: str) -> str:
    """Troca as listas de festivais da página por grelhas de cartazes."""
    if not PAGINA_INDICE.match(pagina):
        return markdown
    pasta = posixpath.dirname(pagina)
    linhas = markdown.split("\n")
    saida: list[str] = []
    grupo: list[Festival] = []
    anos: list[tuple[str, str]] = []

    def fechar() -> None:
        if grupo:
            itens = "".join(_cartao(f, docs, raiz) for f in grupo)
            saida.append(f'\n<ul class="cartazes">{itens}</ul>\n')
            grupo.clear()
        if anos:
            ligacoes = "".join(f'<a href="{escape(u, quote=True)}">{a}</a>' for a, u in anos)
            saida.append(f'\n<nav class="anos" aria-label="Festivais por ano">{ligacoes}</nav>\n')
            anos.clear()

    for linha in linhas:
        m = _LINHA.match(linha)
        a = _ANO.match(linha)
        if m:
            if anos:
                fechar()
            curto, ano = nome_curto(m.group("titulo"))
            alvo = m.group("alvo")
            ficheiro = docs / posixpath.normpath(posixpath.join(pasta, alvo))
            grupo.append(
                Festival(
                    titulo=m.group("titulo"),
                    curto=curto,
                    ano=ano,
                    url=url_de(alvo),
                    cartaz=cartaz_de(ficheiro),
                )
            )
        elif a:
            if grupo:
                fechar()
            anos.append((a.group("ano"), url_de(a.group("alvo"))))
        elif linha.strip() == "" and (grupo or anos):
            continue  # linhas em branco entre itens da mesma lista
        else:
            fechar()
            saida.append(linha)
    fechar()
    return "\n".join(saida)
