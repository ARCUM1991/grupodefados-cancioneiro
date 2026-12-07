"""Gera a página da partitura interactiva de cada música (``musicas/<música>/partitura/``).

As músicas com ``partitura_interactiva`` no catálogo ganham uma página que não
existe em ``docs/``: o conteúdo vem de ``biblioteca.interactiva.pagina``. Como
é gerada, não tem botão "editar" nem entra na pesquisa.
"""

import sys
from pathlib import Path
from urllib.parse import urlparse

from mkdocs.structure.files import File

# como no main.py: o mkdocs não põe a raiz do repo no caminho de importação
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from biblioteca import catalogo, interactiva  # noqa: E402


def on_files(files, config):
    cat = catalogo.carregar("catalogo")
    if cat.config.get("base_url") == "/material":
        cat.config["base_url"] = urlparse(config.get("site_url") or "/").path.rstrip("/") + "/material"
    for slug, m in cat.musicas.items():
        conteudo = interactiva.pagina(cat, slug)
        if conteudo and files.get_file_from_path(interactiva.src_pagina(m)) is None:
            files.append(File.generated(config, interactiva.src_pagina(m), content=conteudo))
    return files
