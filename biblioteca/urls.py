"""Endereços. Todos os endereços de ficheiros do armazenamento saem daqui.

Quando os ficheiros passarem a ser protegidos, é esta função que muda
(por exemplo, para devolver endereços assinados).
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from urllib.parse import quote

VAR_AMBIENTE = "BIBLIOTECA_BASE_URL"


def base_url(config: dict) -> str:
    return (os.environ.get(VAR_AMBIENTE) or config.get("base_url") or "").rstrip("/")


def url_ficheiro(config: dict, caminho: str) -> str:
    drive_id = config.get("drive_ficheiros", {}).get(caminho)
    if drive_id:
        return f"https://drive.google.com/file/d/{quote(drive_id, safe='')}/view"
    return f"{base_url(config)}/{quote(caminho.lstrip('/'))}"


def url_pagina(raiz_site: str, pagina: str) -> str:
    """'musicas/essencia/index.md' -> '<raiz>/musicas/essencia/'."""
    if pagina.endswith("index.md"):
        destino = pagina[: -len("index.md")]
    else:
        destino = pagina[: -len(".md")] + "/"
    return f"{raiz_site.rstrip('/')}/{destino}"


_RECURSO = re.compile(r'(?P<attr>src|href)="(?P<url>[^"?#]*_assets/(?P<caminho>(?:javascripts|stylesheets)/[^"?#]+\.(?:js|css)))"')


def versionar_recursos(site: Path) -> int:
    """Acrescenta ``?v=<início do hash do ficheiro>`` aos scripts e estilos do
    manual (_assets/javascripts, _assets/stylesheets) em todas as páginas.

    O GitHub Pages deixa os ficheiros 10 minutos em cache: logo depois de uma
    publicação, uma página nova podia correr com o biblioteca.js antigo. Com a
    versão no endereço, um ficheiro que mudou é outro endereço.
    Devolve quantas páginas mudaram."""
    hashes: dict[str, str] = {}

    def versao(caminho: str) -> str:
        if caminho not in hashes:
            f = site / "_assets" / caminho
            hashes[caminho] = hashlib.md5(f.read_bytes()).hexdigest()[:10] if f.exists() else ""
        return hashes[caminho]

    def trocar(m: re.Match) -> str:
        v = versao(m.group("caminho"))
        return f'{m.group("attr")}="{m.group("url")}?v={v}"' if v else m.group(0)

    mudadas = 0
    for pagina in site.rglob("*.html"):
        texto = pagina.read_text(encoding="utf-8")
        novo = _RECURSO.sub(trocar, texto)
        if novo != texto:
            pagina.write_text(novo, encoding="utf-8")
            mudadas += 1
    return mudadas
