"""Endereços. Todos os endereços de ficheiros do armazenamento saem daqui.

Quando os ficheiros passarem a ser protegidos, é esta função que muda
(por exemplo, para devolver endereços assinados).
"""

from __future__ import annotations

import os
from urllib.parse import quote

VAR_AMBIENTE = "BIBLIOTECA_BASE_URL"


def base_url(config: dict) -> str:
    return (os.environ.get(VAR_AMBIENTE) or config.get("base_url") or "").rstrip("/")


def url_ficheiro(config: dict, caminho: str) -> str:
    return f"{base_url(config)}/{quote(caminho.lstrip('/'))}"


def url_pagina(raiz_site: str, pagina: str) -> str:
    """'musicas/essencia/index.md' -> '<raiz>/musicas/essencia/'."""
    if pagina.endswith("index.md"):
        destino = pagina[: -len("index.md")]
    else:
        destino = pagina[: -len(".md")] + "/"
    return f"{raiz_site.rstrip('/')}/{destino}"
