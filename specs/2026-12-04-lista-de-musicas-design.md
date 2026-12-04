# Lista de músicas nova

## Porquê

A página Músicas (`/musicas/`) é por onde se chega a cada música. Hoje, no telemóvel, o título, um parágrafo e quatro filas de botões ocupam quase todo o primeiro ecrã, e a primeira música só aparece no fundo. Os cartões têm alturas diferentes, o tipo muda de sítio entre o telemóvel e o computador, e a página não usa o vermelho que o cabeçalho novo das músicas (#227) trouxe.

O Daniel viu propostas numa tela de design e escolheu uma mistura: a **estante** da proposta B (um quadrado por música, com a cor do tipo) com a **procura e a ordenação** da proposta C, e no topo o fundo **3 · Capas dos discos**. Tela: https://claude.ai/artifact/9Bx7mnbP2SQiqu5XtyQVrS (quadros «B + C · telemóvel», «B + C · computador», «3 · Capas dos discos» e «3 · Capas dos discos, computador»).

## Objectivos

- Encontrar uma música depressa: a procura está sempre à mão, ignora acentos e também procura nos outros nomes da música.
- Ver o repertório de relance: o tipo pela cor, o tom, as vezes em palco e se há gravação.
- Ordenar como dá jeito a quem ensaia: pelas mais tocadas, por tom ou de A a Z.
- A mesma linguagem visual da página da música: o vermelho, o tom em letras grandes de contorno, as capas verdadeiras.

## Fora do âmbito

- A página da música, a página Instrumentos, a página inicial e a lista dos festivais ficam como estão.
- A lista dos festivais usa hoje o mesmo código de procura e filtro (`filtroDeMusicas` em `biblioteca.js`). Tem de continuar a funcionar igual.
- Não se acrescentam dados ao catálogo.

## O que seria um falhanço

- Uma página mais larga que o ecrã, ou um título de música que sai do quadrado.
- Texto que não se lê sobre a cor do quadrado.
- A procura a deixar de encontrar uma música por um nome alternativo, ou com acentos.
- A lista dos festivais partida.
- Uma página que mostra «Mais tocadas» e logo a seguir salta para outra ordem (ou o contrário) enquanto carrega.

## Abordagens consideradas

1. **A · Índice de bolso**: uma linha por música, agrupada por letra. A mais rápida para procurar, mas a que o Daniel achou menos apetecível.
2. **B · Estante de discos**: quadrados coloridos por tipo, com as mais tocadas no topo. Bonita, mas sem procura à vista.
3. **C · Repertório de palco**: lista ordenada pelas vezes em palco ou por tom. Útil para o ensaiador, mas seca.
4. **Mistura B + C (escolhida)**: a estante da B, com a procura sempre à vista e a ordenação da C.

## Desenho

### Topo (fundo «3 · Capas dos discos»)

- Faixa vermelha (`--tum-vermelho`; no modo escuro `--tum-vermelho-escuro`, como na página da música).
- Sobrescrito «REPERTÓRIO DA TUNA» e o título «Músicas» grande.
- Três números, como os factos do cabeçalho da música: NO MANUAL (quantas músicas há), EM PALCO (quantas já foram tocadas em festivais), COM CIFRA. Contados na construção do site.
- Por trás, o número de músicas em letras gigantes de contorno (o mesmo desenho do tom gigante das músicas) e as capas verdadeiras dos álbuns em leque. As capas são as do campo `capa:` da discografia, as que já estão no site (#228); um álbum novo com capa entra sozinho no leque.
- No computador, a procura grande fica dentro da faixa, com o atalho «/» para ir logo para ela. As capas ficam entre o título e os números.
- No telemóvel e no tablet (até 76.25em), a barra do site fica vermelha nesta página, como nas páginas das músicas.

### Barra presa ao topo

- No telemóvel: a procura e, por baixo, a ordenação. Fica presa ao topo enquanto se desce a lista.
- No computador: a ordenação à esquerda e os tipos à direita (a procura está na faixa).
- **Ordenação**, três botões: «Mais tocadas» (por omissão), «Por tom», «A–Z». A escolha fica lembrada no browser de cada pessoa.
- **Tipos**: Todas, Originais, Arranjos, Versões, 3.ª parte, Lab e Sem tipo, cada um com um quadradinho da cor dele (é também a legenda das cores) e o número de músicas no computador. Ao escolher um tipo, aparece por baixo o que ele quer dizer (o que o #211 trouxe). No telemóvel, os tipos ficam numa fila que desliza para o lado, por baixo da barra presa.

### Secções, conforme a ordenação

- **Mais tocadas**: «Já foram a palco» (da mais tocada para a menos; empate por nome) e «Ainda não foram a palco» (de A a Z).
- **Por tom**: uma secção por tom («Em D», «Em Em»…), das que têm mais músicas para as que têm menos, e no fim «Sem tom nem cifra». O tom é o mesmo do cabeçalho da música: o do catálogo, ou o primeiro acorde da cifra.
- **A–Z**: uma só secção.
- Cada secção diz quantas músicas tem. Uma secção que fica vazia com a procura ou o tipo escolhido desaparece.

### Os quadrados

- Quadrados iguais: duas colunas no telemóvel, as que couberem no computador (cerca de seis), sempre com o mesmo espaço entre eles.
- **Cor pelo tipo**: original vermelho, arranjo quase preto, versão branco, 3.ª parte amarelo, lab azul, sem tipo cinzento claro. As cores do texto são escolhidas para se lerem em cada fundo, também no modo escuro.
- **Dentro de cada quadrado**: o tipo em maiúsculas pequenas, o nome da música em baixo e, por baixo do nome, uma linha que diz «35× em palco · 2023» ou, para as que nunca foram a palco, o material que têm («cifra · 4 guias», ou «por preparar»). Atrás, o tom em letras grandes de contorno. Se a música tem gravação, a capa do álbum em pequeno no canto de baixo.
- O quadrado inteiro é a ligação para a página da música.

### A procura

- Filtra à medida que se escreve, sem ligar a acentos, e procura também nos nomes alternativos (como hoje).
- Junta-se ao tipo escolhido e à ordenação: procura «tango» com «Por tom» mostra os tangos agrupados por tom.
- Sem resultados: «Nenhuma música com esse nome. Experimenta outro nome ou escolhe «Todas».»

### Sem JavaScript

A página já chega construída na ordem «Mais tocadas», com as secções, para não saltar de ordem ao carregar e para funcionar sem JavaScript. Sem JavaScript não há procura nem ordenação, mas todas as músicas estão lá e são ligações.

### Tablet e computador

Mesma estrutura. A faixa e a barra presa ficam com a largura do conteúdo do site; os quadrados preenchem a largura disponível.

## Como se constrói (o que já está decidido)

- Gerado em Python na construção do site, a partir do catálogo, da discografia e dos festivais (as mesmas funções do cabeçalho da música: `capa_musica.tom`, `festivais_dados.anos_em_palco`, `discografia.gravacoes`).
- O título da página vem da navegação (mkdocs.yml); o `<h1>` «Músicas» é gerado dentro da faixa, para ficar por cima das capas e do número gigante.
- O JavaScript da procura e da ordenação desta lista é separado do que serve a lista dos festivais.
- Fica fora do índice de pesquisa do site, como hoje (`data-search-exclude`).

## Decisões minhas (para o Daniel corrigir)

- «Mais tocadas» é a ordem por omissão.
- O parágrafo «As músicas da Tuna, por ordem alfabética…» sai: a faixa e os botões já dizem o que a página faz.
- No modo escuro, a versão (branca) e o sem tipo (cinzento claro) passam a cinzentos escuros, para os quadrados não acenderem a página.
- Os quadrados não mostram as etiquetas de hoje (Cifra, Tablatura, Partitura, Ouvir): a linha de baixo diz o essencial, e o resto está na página da música.
- **Ordem lembrada sem saltos.** As três ordenações vêm já construídas na página e só uma se vê. Um pequeno script no início da página escolhe a ordem lembrada antes de a página se desenhar, como já se faz com a marca `tem-js`, e volta a escolhê-la quando se navega dentro do site sem recarregar. Sem JavaScript, vê-se «Mais tocadas». Custa cerca de três vezes mais quadrados no HTML (87 músicas), o que é pouco.
- **O atalho «/».** O tema já usa «/» (e «s», «f») para abrir a pesquisa do site. Só na página Músicas, «/» vai para a procura da lista; «s» e «f» continuam a abrir a pesquisa do site.
- **Alvos de toque com 44 px.** Os botões da ordenação e dos tipos ficam com 44 px de altura, e não os 34 a 36 px da tela.

## Verificação

- Testes de unidade: os números do topo, as secções de cada ordenação e a ordem dentro delas, um tom vindo da cifra, uma música sem tom, os nomes alternativos na procura.
- Auditoria de todas as páginas a 320, 390, 768 e 1280 px no Chromium e a 320 e 390 px no WebKit: nenhuma mais larga que o ecrã, alvos de toque com 44 px ou mais, contraste do texto dos quadrados.
- A lista dos festivais: a procura e os botões de década continuam a funcionar.
- Simulador do Xcode (iPhone e iPad), em claro e escuro.
