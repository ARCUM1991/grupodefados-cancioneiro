#!/usr/bin/env bash
# Descarrega a imagem de cada vídeo do YouTube usado no manual, para o site a
# servir ele próprio (sem pedidos ao YouTube até alguém carregar em reproduzir).
#   tools/capas_youtube.sh
# Só descarrega as que faltam. Sem a imagem local, a página usa a do YouTube.
set -euo pipefail
cd "$(dirname "$0")/.."
destino=docs/_assets/images/videos
mkdir -p "$destino"
n=0
for id in $(grep -rhoE 'class="video-youtube" data-id="[A-Za-z0-9_-]+"' docs | sed -E 's/.*data-id="([^"]+)"/\1/' | grep -E '^[A-Za-z0-9_-]{11}$' | sort -u); do
  f="$destino/$id.jpg"
  [ -e "$f" ] && continue
  if curl -sf -m 20 "https://i.ytimg.com/vi/$id/hqdefault.jpg" -o "$f.tmp"; then
    sips -s format jpeg -s formatOptions 68 -Z 480 "$f.tmp" --out "$f" >/dev/null 2>&1 || mv "$f.tmp" "$f"
    rm -f "$f.tmp"
    n=$((n + 1))
  else
    rm -f "$f.tmp"
    echo "sem imagem: $id" >&2
  fi
done
echo "$n imagens descarregadas"
