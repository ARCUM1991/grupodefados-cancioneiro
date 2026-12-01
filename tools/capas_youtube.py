"""Guarda a imagem de cada vídeo do YouTube usado no manual, para o site a servir
ele próprio (sem pedidos ao YouTube até alguém carregar em reproduzir).

    python tools/capas_youtube.py            # só as que faltam
    python tools/capas_youtube.py --refazer  # todas outra vez

Para cada vídeo grava em docs/_assets/images/videos/:
  <id>.jpg       640×360, para ecrãs pequenos
  <id>-1280.jpg  1280×720, para telemóveis com ecrã de alta densidade e computadores

Usa a maior imagem que o YouTube tiver (maxresdefault, senão sddefault, senão
hqdefault), corta as faixas pretas para ficar 16:9 como a capa na página, e
comprime uma só vez (o plugin optimize não volta a mexer nesta pasta). Quando o
YouTube não tem 1280 de largura, a versão "-1280" fica com o tamanho que houver.
Sem a imagem local, a página usa a do YouTube.
"""

import io
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
DESTINO = DOCS / "_assets/images/videos"
# HTML escrito à mão (como-contribuir) e o campo `video:` das noites dos festivais.
PADROES = (
    re.compile(r'class="video-youtube" data-id="([A-Za-z0-9_-]{11})"'),
    re.compile(r"^\s+video:\s*['\"]?([A-Za-z0-9_-]{11})['\"]?\s*$", re.M),
)
TAMANHOS = ("maxresdefault", "sddefault", "hqdefault")
QUALIDADE = 82


def ids_usados() -> list[str]:
    ids = set()
    for f in DOCS.rglob("*.md"):
        texto = f.read_text(encoding="utf-8")
        for p in PADROES:
            ids.update(p.findall(texto))
    return sorted(ids)


def descarregar(vid: str) -> Image.Image | None:
    for nome in TAMANHOS:
        try:
            with urllib.request.urlopen(f"https://i.ytimg.com/vi/{vid}/{nome}.jpg", timeout=20) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        except urllib.error.HTTPError:
            continue
    return None


def em_16_9(im: Image.Image) -> Image.Image:
    """Corta ao centro para 16:9 (tira as faixas pretas das imagens 4:3)."""
    w, h = im.size
    alvo = round(w * 9 / 16)
    if h <= alvo:
        return im
    topo = (h - alvo) // 2
    return im.crop((0, topo, w, topo + alvo))


def gravar(im: Image.Image, largura: int, ficheiro: Path) -> None:
    if im.width > largura:
        im = im.resize((largura, round(im.height * largura / im.width)), Image.LANCZOS)
    im.save(ficheiro, "JPEG", quality=QUALIDADE, optimize=True, progressive=True)


def main() -> int:
    refazer = "--refazer" in sys.argv
    DESTINO.mkdir(parents=True, exist_ok=True)
    feitas = 0
    for vid in ids_usados():
        pequena, grande = DESTINO / f"{vid}.jpg", DESTINO / f"{vid}-1280.jpg"
        if not refazer and pequena.exists() and grande.exists():
            continue
        im = descarregar(vid)
        if im is None:
            print(f"sem imagem: {vid}", file=sys.stderr)
            continue
        im = em_16_9(im)
        gravar(im, 640, pequena)
        gravar(im, 1280, grande)
        feitas += 1
    print(f"{feitas} vídeos com imagem nova")
    return 0


if __name__ == "__main__":
    sys.exit(main())
