"""A cifra é a primeira coisa na página de cada música.

A cifra continua a ser escrita em ``docs/musicas/<música>/cifra.md`` (é aí que
o conversor do Cancioneiro escreve e que se corrige à mão), mas esse ficheiro
já não é uma página do site: o conteúdo entra na página da música, logo a
seguir ao título e ao leitor do Spotify, antes da ficha e do material.

Os endereços antigos (``/musicas/<música>/cifra/``) continuam a funcionar:
reencaminham para ``/musicas/<música>/#cifra``.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

_MARCA = re.compile(r"^<!--.*?-->\s*$", re.M)
_H1 = re.compile(r"^#\s.*\n?", re.M)
# onde a cifra entra: antes da ficha, ou do material, ou da primeira secção
_ANTES = [re.compile(r"^(?:<table class=\"ficha\">|<!--ficha-->)", re.M), re.compile(r"^## ", re.M)]


def ficheiro(docs: Path, slug: str) -> Path:
    return docs / "musicas" / slug / "cifra.md"


def tem_cifra(docs: Path, slug: str) -> bool:
    return ficheiro(docs, slug).exists()


def do_cancioneiro(texto_cifra: str) -> bool:
    """A cifra foi gerada do Cancioneiro (python -m biblioteca.cancioneiro)? Então
    corrige-se no Cancioneiro: uma correcção no ficheiro perde-se na importação seguinte."""
    return "Gerada a partir do Cancioneiro" in texto_cifra


def seccao(texto_cifra: str, editar_url: str | None = None) -> str:
    """O conteúdo de cifra.md como secção '## Cifra' (sem o título nem comentários)."""
    corpo = _MARCA.sub("", _H1.sub("", texto_cifra, count=1)).strip()
    editar = ""
    if do_cancioneiro(texto_cifra):
        editar = (
            '<p class="cifra-editar">Esta cifra vem do Cancioneiro da Tuna: '
            "as correcções fazem-se lá.</p>\n\n"
        )
    elif editar_url:
        editar = (
            f'<p class="cifra-editar"><a href="{escape(editar_url, quote=True)}" '
            'title="Corrigir a cifra no GitHub">Corrigir a cifra</a></p>\n\n'
        )
    return f"## Cifra {{#cifra}}\n\n{corpo}\n\n{editar}"


def inserir(markdown: str, bloco: str) -> str:
    """Põe a secção da cifra antes da ficha (ou da primeira secção)."""
    for padrao in _ANTES:
        m = padrao.search(markdown)
        if m:
            return markdown[: m.start()] + bloco + "\n" + markdown[m.start() :]
    return markdown.rstrip() + "\n\n" + bloco


def redirecionar(site: Path, docs: Path) -> int:
    """Escreve /musicas/<música>/cifra/index.html a reencaminhar para a página da música."""
    n = 0
    for f in sorted((docs / "musicas").glob("*/cifra.md")):
        destino = site / "musicas" / f.parent.name / "cifra" / "index.html"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            "<!doctype html><html lang=\"pt\"><head><meta charset=\"utf-8\">"
            "<title>Cifra</title><meta name=\"robots\" content=\"noindex\">"
            '<link rel="canonical" href="../#cifra">'
            '<meta http-equiv="refresh" content="0; url=../#cifra"></head>'
            '<body><p>A cifra está agora na <a href="../#cifra">página da música</a>.</p></body></html>\n',
            encoding="utf-8",
        )
        n += 1
    return n


_PRIMEIRO_H1 = re.compile(r"^# (.+)$", re.M)


def capa(markdown: str, pilulas: list[str]) -> str:
    """Põe o título da música numa faixa vermelha, com o tom, o tempo e a letra em pílulas.

    O título continua a ser o primeiro '# …' da página (é daí que o MkDocs tira o
    nome da página); só ganha uma classe, e as pílulas vêm logo a seguir.
    """
    m = _PRIMEIRO_H1.search(markdown)
    if not m:
        return markdown
    titulo = re.sub(r"\s*\{[^}]*\}\s*$", "", m.group(1))
    itens = "".join(f"<li>{escape(p)}</li>" for p in pilulas if p)
    lista = f'<ul class="musica-capa__pilulas">{itens}</ul>' if itens else '<div class="musica-capa__fim"></div>'
    bloco = f"# {titulo} {{ .musica-capa__titulo }}\n\n{lista}\n"
    return markdown[: m.start()] + bloco + markdown[m.end() :]
