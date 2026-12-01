"""Arrumação final da página de uma música: tirar as secções vazias e pôr os
atalhos (Cifra, Guias, Partitura…) logo a seguir ao título."""

from __future__ import annotations

import re

# secções escritas à mão que muitas vezes ficam só com o título
_VAZIAVEIS = ("Recursos", "Letra", "Notas", "Notas do autor")
_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
_SECCAO = re.compile(r"^## (?P<titulo>[^\n{]+?)\s*(?:\{[^}]*\})?\n(?P<corpo>.*?)(?=^## |^<nav class=\"vizinhas\"|^<p class=\"pesquisa-sem-acentos\"|\Z)", re.M | re.S)

# (texto do atalho, âncora, marca que diz que a secção existe)
_ATALHOS = [
    ("Cifra", "cifra", "## Cifra"),
    ("Partitura interactiva", "tocar", "## Partitura interactiva"),
    ("Por instrumento", "por-instrumento", "## Por instrumento"),
    ("Partitura", "partitura", "# Partitura {#partitura}"),
    ("Áudio", "audio", "# Áudio {#audio}"),
    ("Onde a tocámos", "onde-a-tocamos", "## Onde a tocámos"),
]
_FIM_DA_CAPA = re.compile(r'^(<ul class="musica-capa__pilulas">.*</ul>|<div class="musica-capa__fim"></div>)\n', re.M)


def sem_seccoes_vazias(markdown: str) -> str:
    def trocar(m: re.Match) -> str:
        if m.group("titulo").strip() in _VAZIAVEIS and not _COMENTARIO.sub("", m.group("corpo")).strip():
            return ""
        return m.group(0)

    return _SECCAO.sub(trocar, markdown)


def atalhos(markdown: str) -> str:
    """A fila de atalhos, ou '' se a página tiver menos de duas secções para saltar."""
    # "## Partitura" (só um tipo de material) ou "### Partitura" (dentro de Material)
    itens = [(t, a) for t, a, marca in _ATALHOS if marca in markdown]
    if len(itens) < 2:
        return ""
    links = "".join(f'<a href="#{a}">{t}</a>' for t, a in itens)
    return f'<nav class="saltos" aria-label="Nesta página">{links}</nav>\n'


def com_atalhos(markdown: str) -> str:
    bloco = atalhos(markdown)
    m = _FIM_DA_CAPA.search(markdown)
    if not bloco or not m:
        return markdown
    return markdown[: m.end()] + "\n" + bloco + markdown[m.end() :]
