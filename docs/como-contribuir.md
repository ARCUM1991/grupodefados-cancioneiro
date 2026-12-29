# Como actualizar

Cada música tem uma página em `docs/musicas/` e um ficheiro YAML em `catalogo/musicas/`. O YAML reúne título, créditos, ficheiros e respectivas fontes.

Para acrescentar um PDF ou Guitar Pro, coloca-o em `docs/material/musicas/<slug>/` e adiciona o caminho ao catálogo. Usa nomes em minúsculas, sem acentos e com hífens. Para áudios ou vídeos da Drive, associa o caminho ao identificador do ficheiro em `drive_ficheiros`, dentro de `catalogo/config.yaml`.

Mantém o URL original no campo `origem`. Não substituas uma versão diferente sem a identificar. Os inventários e a correspondência entre músicas e páginas do cancioneiro estão em `fontes/`.

## Encontrei um erro

Na página da música, abre **Sinalizar erro**, indica o problema e copia a mensagem com a ligação à página. Envia-a ao ensaiador pelo canal habitual do grupo. A mensagem fica no teu dispositivo até a partilhares.

### Depois da revisão pelo ensaiador

Corrige o título ou os créditos no catálogo e o texto na página da música. Se o erro estiver na cifra, corrige primeiro o documento de origem e substitui o PDF. Valida com `python -m biblioteca validar` e `mkdocs build --strict` antes de publicar.

## Ligações das partituras

O botão «Partilhar» conserva os controlos actuais no endereço: `ver=` escolhe as pistas visíveis; `modo=` a pauta ou tablatura; `ouvir=` a mistura; `solo=` e `mudo=` as pistas isoladas ou silenciadas; `vol=` os volumes; `vel=` a velocidade em percentagem; `compassos=` o trecho; `metro=` o metrónomo; `contagem=` a contagem de entrada. Usa o botão para gerar a ligação a partir dos controlos, sem teres de escrever estes parâmetros.
