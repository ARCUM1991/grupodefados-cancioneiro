import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

# O mkdocs não põe a raiz do repo no caminho de importação; sem isto o
# `import biblioteca` falha e o plugin de macros ignora este módulo em silêncio.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from biblioteca import catalogo as _catalogo  # noqa: E402
from biblioteca import render as _render  # noqa: E402

_PAGINA_MUSICA = re.compile(r"^(?:labs/)?musicas/([^/]+)/")


def define_env(env):
    """
    This is the hook for the macros plugin.
    """

    # Load the YAML file
    with open("docs/_data.yaml", "r") as file:
        data = yaml.safe_load(file)

    # When the site is served under a sub-path (e.g. GitHub Pages at
    # /tum-manual-ensaiador/), root-relative paths like /_assets/... must
    # carry that prefix. For the production site the prefix is empty.
    base_path = urlparse(env.conf.get("site_url") or "/").path.rstrip("/")
    for key, value in data.items():
        if isinstance(value, str) and value.startswith("/"):
            data[key] = base_path + value

    # Make the data available as variables in the MkDocs environment
    env.variables.update(data)

    # ------------------------------------------------ biblioteca de material
    # O catálogo (catalogo/) é a fonte de verdade sobre músicas e ficheiros.
    # É lido e validado uma vez por build; nunca se acede à rede.
    cat = _catalogo.carregar("catalogo")
    erros = _catalogo.validar(cat)
    if erros:
        raise RuntimeError(
            "Catálogo inválido:\n" + "\n".join(f"  - {e}" for e in erros)
        )

    docs = Path(env.conf["docs_dir"])
    ctx = _render.Contexto(
        raiz_site=base_path,
        paginas={p.relative_to(docs).as_posix() for p in docs.rglob("*.md")},
    )

    def _slug_da_pagina():
        pagina = getattr(env, "page", None)
        if pagina is None:
            return None
        # MkDocs expõe o caminho em page.file.src_uri; o Zensical em page.path.
        ficheiro = getattr(pagina, "file", None)
        caminho = getattr(ficheiro, "src_uri", None) or getattr(pagina, "path", None) or ""
        m = _PAGINA_MUSICA.match(caminho)
        return m.group(1) if m else None

    @env.macro
    def ficha(slug=None):
        return _render.ficha(cat, slug or _slug_da_pagina())

    @env.macro
    def material(slug=None):
        return _render.material(cat, slug or _slug_da_pagina())

    @env.macro
    def indice_musicas():
        return _render.indice_musicas(cat, ctx)

    @env.macro
    def por_instrumento():
        return _render.por_instrumento(cat, ctx)

    @env.macro
    def estado_biblioteca():
        return _render.estado_biblioteca(cat, ctx)

    @env.macro
    def colecao(slug):
        return _render.colecao(cat, slug)


def on_post_page_macros(env):
    """Depois das macros: as listas de festivais passam a grelha de cartazes."""
    from biblioteca import festivais as _festivais

    pagina = getattr(env, "page", None)
    if pagina is None:
        return
    ficheiro = getattr(pagina, "file", None)
    caminho = getattr(ficheiro, "src_uri", None) or getattr(pagina, "path", None) or ""
    raiz = urlparse(env.conf.get("site_url") or "/").path.rstrip("/")
    env.markdown = _festivais.transformar(
        env.markdown, caminho, Path(env.conf["docs_dir"]), raiz
    )
