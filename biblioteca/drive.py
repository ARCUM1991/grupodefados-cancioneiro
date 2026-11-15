"""Leitura de pastas públicas do Google Drive, sem credenciais.

Usa a vista embutida de pastas (``embeddedfolderview``), que devolve HTML
simples com as entradas de uma pasta partilhada por link. Só lê; nunca
altera nada na Drive.
"""

from __future__ import annotations

import html
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

_ENTRADA = re.compile(
    r'<div class="flip-entry" id="entry-([^"]+)".*?<a href="([^"]+)".*?'
    r'<div class="flip-entry-title">(.*?)</div>',
    re.S,
)
_ID_PASTA = re.compile(r"/folders/([A-Za-z0-9_-]+)")
_AGENTE = "Mozilla/5.0 (biblioteca-tum)"


class ErroDrive(Exception):
    pass


@dataclass
class Entrada:
    nome: str
    id: str
    tipo: str  # "pasta" | "ficheiro" | "gdoc"
    url: str
    resourcekey: Optional[str] = None


def _resourcekey(url: str) -> Optional[str]:
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get(
        "resourcekey", [None]
    )[0]


def interpretar(pagina: str) -> list[Entrada]:
    """Extrai as entradas do HTML de uma vista embutida de pasta."""
    entradas = []
    for id_, href, titulo in _ENTRADA.findall(pagina):
        url = html.unescape(href)
        if "/folders/" in url:
            tipo = "pasta"
        elif "docs.google.com" in url:
            tipo = "gdoc"
        else:
            tipo = "ficheiro"
        entradas.append(
            Entrada(
                nome=html.unescape(titulo).strip(),
                id=id_,
                tipo=tipo,
                url=url,
                resourcekey=_resourcekey(url),
            )
        )
    return entradas


def _id_e_chave(url_ou_id: str) -> tuple[str, Optional[str]]:
    m = _ID_PASTA.search(url_ou_id)
    if m:
        return m.group(1), _resourcekey(url_ou_id)
    return url_ou_id, None


def _abrir(url: str):
    pedido = urllib.request.Request(url, headers={"User-Agent": _AGENTE})
    try:
        return urllib.request.urlopen(pedido, timeout=60)
    except urllib.error.URLError as e:
        raise ErroDrive(f"não foi possível abrir {url}: {e}") from e


def listar(url_ou_id: str) -> list[Entrada]:
    """Lista o conteúdo de uma pasta pública (URL da pasta ou só o ID)."""
    id_, chave = _id_e_chave(url_ou_id)
    consulta = {"id": id_}
    if chave:
        consulta["resourcekey"] = chave
    url = "https://drive.google.com/embeddedfolderview?" + urllib.parse.urlencode(consulta)
    with _abrir(url) as r:
        pagina = r.read().decode("utf-8", "replace")
    if "flip-entries" not in pagina and "flip-entry" not in pagina:
        raise ErroDrive(f"a pasta {id_} não é pública ou não existe")
    return interpretar(pagina)


def percorrer(url_ou_id: str, profundidade: int) -> dict:
    """Árvore ``{nome: Entrada | dict}`` até à profundidade dada (1 = só a pasta)."""
    arvore: dict = {}
    for e in listar(url_ou_id):
        if e.tipo == "pasta" and profundidade > 1:
            arvore[e.nome] = percorrer(e.url, profundidade - 1)
        else:
            arvore[e.nome] = e
    return arvore


def ficheiros_recursivos(url_ou_id: str, prefixo: str = "") -> list[tuple[str, Entrada]]:
    """Todos os ficheiros debaixo de uma pasta, como (caminho relativo, entrada)."""
    resultado = []
    for e in listar(url_ou_id):
        # o nome vem da Drive: uma barra nele não pode criar níveis falsos
        caminho = f"{prefixo}{e.nome.replace('/', '-')}"
        if e.tipo == "pasta":
            resultado += ficheiros_recursivos(e.url, caminho + "/")
        else:
            resultado.append((caminho, e))
    return resultado


def _url_descarga(e: Entrada) -> str:
    if e.tipo == "gdoc":
        m = re.search(r"docs\.google\.com/(document|spreadsheets|presentation)/d/", e.url)
        tipo = m.group(1) if m else "document"
        return f"https://docs.google.com/{tipo}/d/{e.id}/export?format=pdf"
    consulta = {"id": e.id, "export": "download", "confirm": "t"}
    if e.resourcekey:
        consulta["resourcekey"] = e.resourcekey
    return "https://drive.usercontent.google.com/download?" + urllib.parse.urlencode(consulta)


def descarregar(e: Entrada, destino: Path) -> Path:
    """Descarrega um ficheiro para ``destino`` (caminho completo do ficheiro)."""
    if e.tipo == "pasta":
        raise ErroDrive(f"{e.nome} é uma pasta")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with _abrir(_url_descarga(e)) as r:
        tipo = r.headers.get("Content-Type", "")
        dados = r.read()
    if tipo.startswith("text/html") and not e.nome.lower().endswith((".html", ".htm")):
        raise ErroDrive(
            f"a Drive devolveu uma página em vez do ficheiro '{e.nome}' "
            "(pode exigir sessão ou ter excedido a quota de descargas)"
        )
    destino.write_bytes(dados)
    return destino
