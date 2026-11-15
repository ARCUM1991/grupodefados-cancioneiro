"""Inventário: das pastas da Drive para entradas mínimas no catálogo.

A Drive organiza o mesmo repertório de três maneiras (``GUIAS`` por
instrumento, ``Partituras`` e ``Pautas`` por música) e com nomes diferentes
para a mesma música. Aqui juntam-se numa só entrada por música.
"""

from __future__ import annotations

from collections import Counter

from .catalogo import Musica
from .nomes import slugificar

ARTIGOS = {"o", "a", "os", "as"}
IGNORAR = {"tablaturas", "outros", "imprimir", "missa", "missas", "instrumental"}


def chave(nome: str) -> str:
    """Chave de comparação: slug sem artigo inicial. 'O Sonho' e 'Sonho' -> 'sonho'."""
    partes = slugificar(nome).split("-")
    if len(partes) > 1 and partes[0] in ARTIGOS:
        partes = partes[1:]
    return "-".join(partes)


def _melhor_nome(nomes: list[str]) -> str:
    """O nome com mais acentos (o mais cuidado); em empate, o mais usado."""
    contagem = Counter(nomes)

    def peso(n: str):
        return (sum(1 for c in n if ord(c) > 127), contagem[n], len(n))

    return max(contagem, key=peso)


def nome_da_musica(caminho: str, instrumentos: dict[str, str]) -> str | None:
    """De 'GUIAS/Bandolim/Essência' ou 'Partituras/Essência' tira 'Essência'."""
    partes = caminho.split("/")
    topo = slugificar(partes[0])
    if topo == "guias":
        if len(partes) == 3 and slugificar(partes[1]) in instrumentos:
            nome = partes[2]
        elif len(partes) == 2 and slugificar(partes[1]) not in instrumentos:
            nome = partes[1]  # GUIAS/<música> directamente
        else:
            return None
    elif len(partes) == 2:
        nome = partes[1]
    else:
        return None
    return None if slugificar(nome) in IGNORAR else nome


def construir(
    caminhos: list[str],
    existentes: dict[str, Musica],
    instrumentos: dict[str, str],
    equivalencias: dict[str, str] | None = None,
) -> list[Musica]:
    """Junta os caminhos da Drive por música. Devolve as músicas novas ou alteradas.

    Nunca toca em ``ficheiros``, ``ficha`` ou ``estado`` de uma música existente:
    só acrescenta a ``drive`` e a ``nomes_alternativos``.
    """
    equivalencias = equivalencias or {}
    por_chave: dict[str, Musica] = {}
    for m in existentes.values():
        for nome in [m.slug, m.titulo, *m.nomes_alternativos]:
            por_chave.setdefault(chave(nome), m)

    def resolver(nome: str) -> str:
        c = chave(nome)
        return chave(equivalencias.get(c, equivalencias.get(slugificar(nome), c)))

    grupos: dict[str, list[tuple[str, str]]] = {}
    for caminho in caminhos:
        nome = nome_da_musica(caminho, instrumentos)
        if nome:
            grupos.setdefault(resolver(nome), []).append((nome, caminho))

    alteradas = []
    for c, itens in sorted(grupos.items()):
        nomes = [n for n, _ in itens]
        musica = por_chave.get(c)
        if musica is None:
            titulo = _melhor_nome(nomes)
            musica = Musica(slug=slugificar(titulo), titulo=titulo)
            por_chave[c] = musica
        ingeridos = [f.origem for f in musica.ficheiros if f.origem]
        antes = (list(musica.drive), list(musica.nomes_alternativos))
        for nome, caminho in itens:
            ja = any(o.startswith(caminho.rstrip("/") + "/") for o in ingeridos)
            if caminho not in musica.drive and not ja:
                musica.drive.append(caminho)
            if nome != musica.titulo and nome not in musica.nomes_alternativos:
                musica.nomes_alternativos.append(nome)
        musica.drive.sort()
        musica.nomes_alternativos.sort()
        if (musica.drive, musica.nomes_alternativos) != antes or musica.slug not in existentes:
            alteradas.append(musica)
    return alteradas
