# Biblioteca de material do manual — desenho

Data: 2026-11-15 · Estado: por aprovar

## Intenção

O material de repertório da TUM (guias por instrumento, partituras, pautas,
áudios, cancioneiros) vive numa pasta de Google Drive com três lógicas de
organização diferentes e nomes inconsistentes. O manual tem 12 páginas de
música, quase todas notas soltas, e remete para "está na Drive".

Queremos que o manual seja o sítio onde um ensaiador consulta **todo** o
material de uma música, com a experiência mais completa possível: ver a
partitura e as guias na página, ouvir os áudios, ler letra e cifra, e
descarregar. Os ficheiros passam a viver num armazenamento próprio no Azure e
são ingeridos **música a música**, à medida que cada uma é trabalhada no manual.

## Objectivos

- Cada música tem uma página com formato único e todo o seu material
  consultável sem sair do manual.
- Um catálogo único no repo é a fonte de verdade sobre que músicas existem e
  que ficheiros cada uma tem.
- Ingerir uma música é um comando, e o resultado é revisto num PR.
- Vê-se de relance o que já está no manual e o que ainda só existe na Drive.
- Funciona bem em telemóvel (é onde se consulta durante o ensaio).

## Fora de âmbito

- Autenticação. Nesta fase os ficheiros são públicos. (Ver "Preparar a
  autenticação".)
- Reorganizar ou apagar o que está na Drive. A Drive é só lida.
- Migrar tudo de uma vez.
- Pastas da Drive que não são repertório: `Festivais`, `Missas`,
  `RÉCITA TMUM`, `Digressão Suíça 2023`, `Fotos`, `fotos fitu`.
- Transcrever partituras para texto. Só letra e cifra são texto.

## O que seria um fracasso

- Um ficheiro aparecer no site sem ter passado por revisão.
- A construção do site falhar porque o Azure está em baixo.
- Voltar a haver páginas de música com formatos diferentes.
- Quem mantém o manual ter de editar duas listas para a mesma coisa.

## Restrições e ponto de partida

- Site: MkDocs Material, publicado no GitHub Pages por
  `.github/workflows/pages.yml` com `mkdocs build --strict`.
- Já existe `mkdocs-macros-plugin` com `main.py`, que carrega
  `docs/_data.yaml` como variáveis.
- Já existe `cdn_music_dir` em `docs/_data.yaml`, a apontar para um
  DigitalOcean Spaces, usado só em `docs/musicas/sonho/guia-vozes.md` (5
  áudios). Passa a ser substituído pelo Azure; esses 5 áudios migram na
  ingestão do Sonho. Não confirmei se esse Spaces ainda responde.
- Cifras já têm formato próprio: `<div class="chords">` com `[Acorde]`
  inline, processado por `markdown-it-chords` em `extra.js`. Mantém-se.
- A pasta da Drive é acessível por link público, sem sessão.
- O conector de Drive desta sessão não alcança a pasta (ID antigo com
  `resourcekey`); a ingestão não pode depender dele.
- `az` não está instalado na máquina do Daniel.

## Abordagens consideradas

| | Onde vive a verdade | Prós | Contras |
|---|---|---|---|
| **A. Catálogo no repo** (escolhida) | Ficheiro de dados no repo | Revisão por PR, histórico, build offline, vistas derivadas | Catálogo e Azure podem desalinhar-se |
| B. Azure é a verdade | Listagem do armazenamento no build | Carregar um ficheiro basta | Sem revisão; build depende do Azure; nomes carregam tudo |
| C. Lista em cada página | Cabeçalho de cada página | Simples | Vistas cruzadas difíceis; formatos divergem |

Escolhida pelo Daniel: **A**. O desalinhamento resolve-se com uma verificação
automática (abaixo).

## Desenho

### Armazenamento (Azure)

- Uma conta de Azure Storage com um contentor de blobs com leitura pública
  anónima ao nível do blob (sem listagem pública).
- CORS configurado para permitir `GET`/`HEAD` e pedidos por intervalo
  (`Range`) a partir dos domínios do site (produção e `localhost`), para o
  leitor de PDF e o áudio funcionarem.
- Caminhos previsíveis, tudo em minúsculas, sem acentos nem espaços:

  ```
  musicas/<slug>/partitura/<nome>.pdf
  musicas/<slug>/guias/<instrumento>/<nome>.<ext>
  musicas/<slug>/audio/<nome>.mp3
  cancioneiros/<nome>.pdf
  teoria/<instrumento>/<nome>.<ext>
  ```

- Os ficheiros são imutáveis depois de carregados: uma versão nova entra com
  nome novo e o catálogo passa a apontar para ela. Permite cache longa.

### Catálogo

- Um ficheiro por música: `catalogo/musicas/<slug>.yaml`, fora de `docs/`.
  (Um ficheiro por música em vez de um único ficheiro grande, para os PR de
  ingestão não colidirem.)
- Campos por música:
  - `titulo`, `slug`, `nomes_alternativos` (para casar com os nomes da Drive:
    "Dó Menor" / "Dó Menor Entunado", "Sonho" / "O Sonho")
  - `estado`: `repertorio` | `arquivo` | `labs` | `por-classificar`
  - `ficha`: tonalidade, tempo, música, letra, arranjo, estreia (todos
    opcionais)
  - `ficheiros`: lista de `{tipo, instrumento?, titulo, caminho, origem}`
    onde `tipo` é `partitura` | `guia` | `audio` | `tablatura` | `outro`,
    `caminho` é relativo à raiz do armazenamento, e `origem` é o endereço na
    Drive de onde veio
  - `drive`: pastas da Drive ainda por ingerir para esta música (alimenta o
    estado "ainda só na Drive")
  - `pagina`: caminho da página em `docs/`, por omissão
    `musicas/<slug>/index.md`. As músicas em `labs` ficam onde estão
    (`docs/labs/musicas/<slug>/`), sem mudar endereços, e aparecem no índice
    geral com o estado `labs`.
- Um vocabulário fechado de instrumentos em `catalogo/instrumentos.yaml`
  (slug + nome a mostrar), a partir das 19 pastas de `GUIAS`. `vozes` é um
  instrumento como os outros.
- O `tipo` diz para que serve o ficheiro, não o formato: uma guia de voz em
  MP3 é `tipo: guia`, `instrumento: vozes`, com um campo opcional `voz`
  (`baixo`, `medio-baixo`, `medio-alto`, `alto`), e fica em
  `musicas/<slug>/guias/vozes/`. `tipo: audio` é só para gravações de
  referência da música inteira. O leitor (PDF, áudio, descarregar) escolhe-se
  pela extensão.
- Material que não é de uma música (cancioneiros, teoria por instrumento)
  tem o seu próprio ficheiro, `catalogo/colecoes.yaml`, com a mesma forma de
  entrada de ficheiro. O esquema e a verificação cobrem-no desde a fase 1;
  as páginas que o mostram (Cancioneiros, e teoria dentro de Instrumentos)
  entram na fase 3.
- `catalogo/config.yaml` com o endereço base do armazenamento. **É o único
  sítio onde esse endereço aparece.**

### Páginas

- A página de cada música continua a ser um `index.md` escrito à mão em
  `docs/musicas/<slug>/`, com as notas, histórias e letra. A cifra continua
  em `cifra.md` no formato actual.
- O material vem de macros que lêem o catálogo, por exemplo
  `{{ ficha() }}` e `{{ material() }}`, que geram: a ficha, a partitura num
  leitor embutido, as guias agrupadas por instrumento (cada uma abre no
  leitor, com botão de descarregar), e os áudios com leitor.
- `docs/musicas/index.md` passa a ser gerado do catálogo: tabela de músicas
  com estado e o que cada uma tem.
- `docs/instrumentos/index.md` ganha a vista inversa: por instrumento, que
  músicas têm guia e quais faltam.
- Uma página "Estado da biblioteca" lista o que está no manual e o que ainda
  só existe na Drive.
- Um modelo de página de música em `como-contribuir.md`, para todas
  nascerem iguais.

### Leitores

- **PDF:** PDF.js, servido pelo próprio site (não por CDN de terceiros), num
  componente embutido com paginação, zoom e ecrã inteiro. O leitor nativo do
  browser não serve: no iPhone mostra só a primeira página.
- **Áudio:** elemento `<audio>` nativo, como já se usa no Sonho.
- **Outros formatos** (imagens, MuseScore, Guitar Pro, etc.): só link de
  descarregar, com o tipo indicado.

### Ingestão

- Um comando na raiz do repo, por música, por exemplo
  `python tools/ingerir.py <slug> <pasta-local-ou-link-da-drive>...`
- O que faz:
  1. obtém os ficheiros (pasta local já descarregada, ou descarrega do link
     público da Drive);
  2. propõe para cada um o tipo, o instrumento e o nome normalizado, e mostra
     a proposta para confirmar antes de fazer qualquer coisa;
  3. carrega para o Azure, recusando sobrepor um blob existente;
  4. escreve/actualiza `catalogo/musicas/<slug>.yaml`;
  5. cria `docs/musicas/<slug>/index.md` a partir do modelo, se não existir.
- O resultado é um diff no repo, que segue por PR.
- Credenciais do Azure só na máquina de quem ingere (login `az` ou variável
  de ambiente). Nunca no repo.

### Verificações

- No CI, sem rede: os ficheiros do catálogo são válidos (campos, vocabulário
  de instrumentos, caminhos bem formados, slugs únicos).
- Comando separado, com rede, corrido à mão ou agendado: cada `caminho` do
  catálogo responde no Azure, e não há blobs no Azure que o catálogo não
  conheça. Não bloqueia a construção do site.

### Preparar a autenticação

- Todos os endereços de ficheiros são construídos numa única função, a partir
  de `catalogo/config.yaml`. Passar a ficheiros protegidos é mudar essa
  função (por exemplo, para endereços assinados) e o contentor.
- Nada no catálogo guarda endereços completos.

## Entrega por fases

1. **Fundações:** armazenamento no Azure, catálogo, macros, leitores, modelo
   de página, verificação no CI.
2. **Piloto com duas músicas:** Sonho (já tem cifra, guias de voz e áudios no
   Spaces antigo) e Essência (tem partitura, partes de sopros e MP3 na
   Drive). Serve para afinar o formato antes de escalar.
3. **Comando de ingestão** afinado com o que o piloto ensinou, e vistas
   derivadas (índice, por instrumento, estado, cancioneiros, teoria).
   Inclui o **inventário de toda a Drive** (decidido pelo Daniel): percorrer
   `GUIAS`, `Partituras` e `Pautas`, casar os nomes diferentes da mesma
   música, e criar para cada uma (~40) uma entrada mínima no catálogo com
   título, nomes alternativos e pastas de origem em `drive`. A
   correspondência de nomes é revista pelo Daniel no PR. As 12 páginas
   actuais passam para o formato único nesta fase, mantendo o texto que têm.
4. **Ingestão contínua**, música a música. Fora deste projecto.

## Decisões minhas (não discutidas — corrigir se não servirem)

- Catálogo em `catalogo/`, um YAML por música.
- PDF.js alojado no próprio site.
- Blobs imutáveis, versões novas com nome novo.
- Piloto com Sonho e Essência.
- Estado inicial de todas as músicas: `por-classificar`.
- A ingestão é corrida só pelo Daniel, na máquina dele, com o login dele no
  Azure. Abrir a outros ensaiadores (credenciais partilhadas, comando mais
  defensivo) fica para depois.
- O armazenamento é criado por um script de aprovisionamento no repo, que
  usa o `az`; o Daniel instala o `az` e faz login.
- Este documento fica em `specs/` na raiz e não em `docs/`, porque o MkDocs
  publicaria tudo o que está em `docs/`.

## Por confirmar com o Daniel

- Existe uma subscrição Azure para usar, e em que região criar o
  armazenamento?
- Domínio de produção do site, para o CORS: `manual-ensaiador.tum.pt`, o
  endereço `github.io`, ou ambos?
- Qual dos ~12 `Cancioneiro_TUM` da Drive é o actual?
- O Spaces antigo da DigitalOcean ainda existe, ou os 5 áudios do Sonho têm
  de ser recuperados de outro sítio?

## Deixado a quem implementa

- Estrutura interna das macros e do comando de ingestão.
- Como descarregar de um link público da Drive (ferramenta ou biblioteca).
- Aspecto visual dos leitores e das tabelas, dentro do tema actual.
- Nomes exactos de recursos no Azure.
