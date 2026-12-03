#!/bin/bash
# Converte guias de vídeo que os telemóveis não tocam (AVI, MOV em HEVC, 3GP)
# ou que pesam demais para os dados móveis para MP4 (H.264 + AAC, 720p: o lado
# maior até 1280 px) ou, se só tiverem som, para M4A. Quando o nome novo seria
# igual ao antigo (um MP4 grande), o novo fica com "-720p" no fim, para nunca
# substituir o original no Azure.
#
#   1. escrever em lista.txt, ao lado deste ficheiro, os caminhos a converter
#      (os de `caminho:` no catálogo), um por linha;
#   2. correr este script: descarrega do Azure, converte para novo/ e apaga o
#      original descarregado (um de cada vez, para não encher o disco);
#   3. trocar os caminhos no catálogo pelos novos (2.ª coluna de resultado.tsv)
#      e enviar com `python -m biblioteca enviar novo/`.
#
# Precisa de ffmpeg. Os ficheiros antigos ficam no Azure; apagam-se à mão.
D="$(cd "$(dirname "$0")" && pwd)"
BASE=https://tummanual.blob.core.windows.net/material
mkdir -p "$D/orig" "$D/novo"
: > "$D/resultado.tsv"
while IFS= read -r c; do
  [ -z "$c" ] && continue
  in="$D/orig/$(basename "$c")"
  curl -sfL "$BASE/$c" -o "$in" || { printf '%s\tERRO-descarregar\n' "$c" >> "$D/resultado.tsv"; continue; }
  tam_in=$(stat -f%z "$in")
  video=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$in" 2>/dev/null | head -1)
  if [ -n "$video" ] && [ "$video" != "mjpeg" ] && [ "$video" != "png" ]; then
    novo="${c%.*}.mp4"; [ "$novo" = "$c" ] && novo="${c%.*}-720p.mp4"
    out="$D/novo/$novo"; mkdir -p "$(dirname "$out")"
    ffmpeg -nostdin -v error -y -i "$in" -map 0:v:0 -map 0:a:0? -c:v libx264 -preset medium -crf 24 \
      -vf "scale=w='min(iw,1280)':h='min(ih,1280)':force_original_aspect_ratio=decrease:force_divisible_by=2" -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$out" \
      && estado=ok || estado=ERRO-converter
  else
    novo="${c%.*}.m4a"; out="$D/novo/$novo"; mkdir -p "$(dirname "$out")"
    ffmpeg -nostdin -v error -y -i "$in" -vn -c:a aac -b:a 128k -movflags +faststart "$out" \
      && estado=ok || estado=ERRO-converter
  fi
  tam_out=$(stat -f%z "$out" 2>/dev/null || echo 0)
  dur_in=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in" 2>/dev/null)
  dur_out=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out" 2>/dev/null)
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$c" "$novo" "$estado" "$video" "$tam_in" "$tam_out" "$dur_in" "$dur_out" >> "$D/resultado.tsv"
  command rm -f "$in"
done < "$D/lista.txt"
echo FIM >> "$D/resultado.tsv"
