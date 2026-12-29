"""Encontrar e orientar: o localizador da página inicial, as palavras sem
acentos para a pesquisa do site, o caminho de regresso, o anterior/seguinte e
"onde se corrige isto"."""

from __future__ import annotations

import json
import re
import unicodedata
from html import escape, unescape


def sem_acentos(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t.lower())).strip()


def nomes_sem_acentos(*textos: str) -> list[str]:
    """Os títulos (e outros nomes) sem acentos, para a pesquisa do site encontrar
    "boemia" ou "palmares". Só os que mudam ao tirar os acentos, sem repetir."""
    vistos, out = set(), []
    for t in textos:
        s = sem_acentos(t or "")
        if s and s != re.sub(r"\s+", " ", (t or "").lower()).strip() and s not in vistos:
            vistos.add(s)
            out.append(s)
    return out


_PALAVRA = re.compile(r"[^\W\d_]+")
_ETIQUETA = re.compile(r"<[^>]+>")


def indice_sem_acentos(indice: dict, nomes: dict[str, list[str]] | None = None) -> int:
    """Acrescenta a cada entrada do índice de pesquisa (search_index.json do
    Material) as suas palavras acentuadas escritas sem acentos, num parágrafo
    escondido. Assim "coracao" encontra o mesmo que "coração" no texto todo, e
    não só nos títulos; os resultados continuam a mostrar o texto original.

    ``nomes``: por página (endereço, ex. "musicas/sonho/"), outros nomes sem
    acentos (títulos, nomes alternativos), que entram na entrada da página.
    Devolve quantas entradas mudaram."""
    nomes = nomes or {}
    mudadas = 0
    for doc in indice.get("docs", []):
        texto = doc.get("text") or ""
        limpo = unescape(_ETIQUETA.sub(" ", f"{doc.get('title') or ''} {texto}"))
        novas: dict[str, None] = dict.fromkeys(nomes.get(doc.get("location", ""), []))
        for palavra in _PALAVRA.findall(limpo):
            sem = sem_acentos(palavra)
            if len(sem) > 2 and sem != palavra.lower():
                novas.setdefault(sem, None)
        if novas:
            doc["text"] = f'{texto}<p class="pesquisa-sem-acentos">{" ".join(novas)}</p>'
            mudadas += 1
    return mudadas


def vizinhas(anterior: tuple[str, str] | None, seguinte: tuple[str, str] | None,
             rotulos: tuple[str, str] = ("Anterior", "Seguinte")) -> str:
    """Ligações para a página anterior e a seguinte, (título, endereço) cada."""
    if not anterior and not seguinte:
        return ""
    partes = []
    if anterior:
        partes.append(
            f'<a class="vizinhas__anterior" href="{escape(anterior[1], quote=True)}">'
            f"<small>← {rotulos[0]}</small>{escape(anterior[0])}</a>"
        )
    if seguinte:
        partes.append(
            f'<a class="vizinhas__seguinte" href="{escape(seguinte[1], quote=True)}">'
            f"<small>{rotulos[1]} →</small>{escape(seguinte[0])}</a>"
        )
    # data-search-exclude: fora do índice de pesquisa (aparecia no texto dos resultados)
    return f'\n\n<nav class="vizinhas" data-search-exclude aria-label="Páginas vizinhas">{"".join(partes)}</nav>\n'


def onde_corrigir(itens: list[tuple[str, str, str | None]], contribuir_url: str) -> str:
    """Caixa "Encontraste um erro?" no fim das páginas de músicas e festivais.

    Cada item: (o que se corrige, onde está, endereço para o editar ou None
    quando não se corrige no repositório, como as cifras do Cancioneiro).
    """
    if not itens:
        return ""
    linhas = []
    for oque, onde, url in itens:
        if url:
            linhas.append(
                f'<li><a href="{escape(url, quote=True)}">{escape(oque)}</a> '
                f"<code>{escape(onde)}</code></li>"
            )
        else:
            linhas.append(f"<li>{escape(oque)}: {escape(onde)}</li>")
    return (
        '\n\n<aside class="onde-corrigir" data-search-exclude aria-label="Onde se corrige esta página">'
        '<p class="onde-corrigir__titulo">Encontraste um erro? Corrige-se aqui:</p>'
        f'<ul>{"".join(linhas)}</ul>'
        '<p class="onde-corrigir__nota">As ligações abrem o ficheiro no GitHub e pedem acesso ao '
        f'repositório da Tuna. <a href="{escape(contribuir_url, quote=True)}">Como contribuir</a></p>'
        "</aside>\n"
    )


def localizador(entradas: list[dict]) -> str:
    """Caixa de procura da página inicial: encontra músicas, festivais e secções
    pelo nome enquanto se escreve, sem ligar a acentos (o resto faz o biblioteca.js).

    Cada entrada: {"t": título, "u": endereço, "g": grupo, "p": texto de procura}.
    """
    dados = json.dumps(entradas, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (
        '<div class="localizador">'
        '<label class="localizador__caixa"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.5 3A6.5 6.5 0 0 1 16 9.5c0 1.61-.59 3.09-1.56 4.23l.27.27h.79l5 5-1.5 1.5-5-5v-.79l-.27-.27A6.52 6.52 0 0 1 9.5 16 6.5 6.5 0 0 1 3 9.5 6.5 6.5 0 0 1 9.5 3m0 2C7 5 5 7 5 9.5S7 14 9.5 14 14 12 14 9.5 12 5 9.5 5"/></svg>'
        '<input type="search" class="localizador__texto" placeholder="Procurar música ou festival" '
        'aria-label="Procurar uma música ou um festival" autocomplete="off" role="combobox" '
        'aria-autocomplete="list" aria-expanded="false" aria-controls="localizador-resultados"></label>'
        '<ul class="localizador__resultados" id="localizador-resultados" role="listbox" aria-label="Sugestões" hidden></ul>'
        f'<script type="application/json" class="localizador__dados">{dados}</script>'
        "</div>"
    )
