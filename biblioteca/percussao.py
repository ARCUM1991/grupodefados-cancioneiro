"""Percussão: o que levar e como tocar, por música, e os kits para as saídas.

Os dados estão em ``catalogo/percussao.yaml`` (vieram das folhas "Percussão de
Cada Música" e "Percussão Kit Mínimo-Médio" da Drive). Cada instrumento é uma
lista ``[nome]`` ou ``[nome, nota]``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml


@dataclass
class Percussao:
    kits: list[tuple[str, list[tuple[str, str]]]] = field(default_factory=list)
    musicas: dict[str, list[tuple[str, str]]] = field(default_factory=dict)


def _itens(lista) -> list[tuple[str, str]]:
    out = []
    for item in lista or []:
        if not 1 <= len(item) <= 2:
            raise ValueError(f"percussão: {item!r} tem vírgulas a mais (põe o nome e a nota entre aspas)")
        nome, *resto = item
        out.append((str(nome), str(resto[0]) if resto else ""))
    return out


def carregar(caminho: Path) -> Percussao:
    if not caminho.exists():
        return Percussao()
    d = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    return Percussao(
        kits=[(k["nome"], _itens(k.get("instrumentos"))) for k in d.get("kits") or []],
        musicas={slug: _itens(v) for slug, v in (d.get("musicas") or {}).items()},
    )


def _tabela(itens: list[tuple[str, str]]) -> str:
    linhas = "".join(
        f"<tr><td>{escape(nome)}</td><td>{escape(nota)}</td></tr>" for nome, nota in itens
    )
    return (
        '<table class="percussao"><thead><tr><th>Instrumento</th><th>Como</th></tr></thead>'
        f"<tbody>{linhas}</tbody></table>\n"
    )


def seccao(dados: Percussao, slug: str, raiz: str = "") -> str:
    """'## Percussão' para a página de uma música, ou '' se não houver dados."""
    if slug not in dados.musicas:
        return ""
    itens = dados.musicas[slug]
    kits = f'<p class="percussao-kits"><a href="{raiz}/instrumentos/percussao/">Kits para as saídas</a></p>\n'
    if not itens:
        return f"## Percussão {{#percussao}}\n\nEsta música não leva percussão.\n\n{kits}"
    return f"## Percussão {{#percussao}}\n\n{_tabela(itens)}\n{kits}"


def inserir(markdown: str, bloco: str) -> str:
    """Põe a percussão antes do material (ou dos recursos, ou das notas)."""
    if not bloco:
        return markdown
    # o material geral pode vir só como "Partitura" ou "Áudio" (render.material)
    # ("## Partitura {" e não "## Partitura": a "## Partitura interactiva" vem antes de tudo isto)
    for marca in ("\n## Material", "\n## Partitura {", "\n## Partitura\n", "\n## Áudio", "\n## Outros ficheiros", "\n## Recursos", "\n## Notas"):
        i = markdown.find(marca)
        if i >= 0:
            return markdown[: i + 1] + bloco + "\n" + markdown[i + 1 :]
    return markdown.rstrip() + "\n\n" + bloco


def pagina(dados: Percussao, titulos: dict[str, str], raiz: str = "") -> str:
    """Os kits e a lista de músicas com o que cada uma leva (página de instrumentos)."""
    partes = []
    for nome, itens in dados.kits:
        partes.append(f"### {nome}\n\n{_tabela(itens)}")
    linhas = []
    for slug in sorted(dados.musicas, key=lambda s: titulos.get(s, s).casefold()):
        itens = dados.musicas[slug]
        o_que = ", ".join(n for n, _ in itens) if itens else "Sem percussão"
        linhas.append(
            f'<tr><td><a href="{raiz}/musicas/{slug}/#percussao">{escape(titulos.get(slug, slug))}</a></td>'
            f"<td>{escape(o_que)}</td></tr>"
        )
    partes.append(
        "## Por música\n\n"
        '<table class="percussao"><thead><tr><th>Música</th><th>Percussão</th></tr></thead>'
        f"<tbody>{''.join(linhas)}</tbody></table>"
    )
    return "\n\n".join(partes) + "\n"
