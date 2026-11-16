#!/usr/bin/env bash
# Gera miniaturas leves dos cartazes dos festivais, para a grelha do índice.
#   tools/miniaturas_cartazes.sh
# Só cria as que faltam. Usa o `sips` (macOS); noutros sistemas, o índice
# usa o cartaz original quando não há miniatura.
set -euo pipefail
cd "$(dirname "$0")/../docs/_assets/images/posters"
n=0
for f in */*.jpg */*.jpeg */*.png; do
  [ -e "$f" ] || continue
  case "$f" in miniaturas/*) continue ;; esac
  destino="miniaturas/${f%.*}.jpg"
  [ -e "$destino" ] && continue
  mkdir -p "$(dirname "$destino")"
  sips -s format jpeg -s formatOptions 62 -Z 360 "$f" --out "$destino" >/dev/null
  n=$((n + 1))
done
echo "$n miniaturas criadas"
