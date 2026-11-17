"""Tablaturas de bandolim na página de cada música.

Como a cifra: escreve-se em ``docs/musicas/<música>/tablatura.md`` (fora do
build) e entra na página da música logo a seguir à cifra, antes da ficha.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from biblioteca.cifras import _H1, _MARCA


def ficheiro(docs: Path, slug: str) -> Path:
    return docs / "musicas" / slug / "tablatura.md"


def tem_tablatura(docs: Path, slug: str) -> bool:
    return ficheiro(docs, slug).exists()


def seccao(texto: str, editar_url: str | None = None) -> str:
    corpo = _MARCA.sub("", _H1.sub("", texto, count=1)).strip()
    editar = ""
    if editar_url:
        editar = (
            f'<p class="cifra-editar"><a href="{escape(editar_url, quote=True)}" '
            'title="Corrigir a tablatura no GitHub">Corrigir a tablatura</a></p>\n\n'
        )
    return f"## Tablatura (bandolim) {{#tablatura}}\n\n<div class=\"tablatura\" markdown>\n\n{corpo}\n\n</div>\n\n{editar}"
