# Cabeçalho novo da página da música

## Porquê

A página da música abre com uma faixa vermelha (título e pílulas), e por baixo, em três filas soltas, «Marcar como favorita», os atalhos e o cartão do Spotify. Num telemóvel de 390 px a cifra só começa no fundo do primeiro ecrã, e o que a pessoa mais quer saber ao abrir uma música (em que tom está, como soa, onde está a parte dela) fica espalhado.

O Daniel viu cinco propostas numa tela de design e escolheu a **E · Cartaz com o disco**: o cabeçalho vermelho inteiro, com o disco e o leitor lá dentro e uma barra de acções em vez dos separadores. Tela: https://claude.ai/artifact/NAjP4DaNR5b4PR4RH5ARZA (quadro «E · Cartaz com o disco»; o quadro «B · ao deslizar» mostra a ideia da barra presa).

## Os dados que existem

O quadro E foi desenhado com a Alborada Minhota, que é das músicas mais completas. Das 92 músicas do catálogo:

| Dado | Músicas |
|---|---|
| Tom no catálogo (`ficha.tonalidade`) | 2 |
| Tempo | 1 |
| Estreia | 3 |
| Música / letra / arranjo | 20 / 16 / 7 |
| Classificação (original, versão, arranjo, terceira parte, lab) | 47 |
| Cifra | 52 |
| Gravação na discografia | 42 |
| Actuações em festivais | 42 |

O cabeçalho tem por isso de ficar bem **com poucos dados**: é esse o caso normal. Os quadros «E · música típica (sem ficha)» (Adeus é Sempre Adeus) e «E · música com poucos dados» (Ai Coração) mostram-no.

## Objectivos

- Um cabeçalho que diz logo o tom, de quem é a música, a estreia e quantas vezes foi tocada, e que deixa ouvir a gravação sem sair do topo.
- Uma só barra de acções para saltar para a cifra, para o naipe da pessoa e para o resto.
- Continuar a caber e a funcionar de 320 a 1280 px, no Safari do iPhone e no Chrome, em claro e em escuro.

## Fora do âmbito

- A cifra, os painéis «Por instrumento», a ficha a meio da página e o resto do corpo ficam como estão.
- A página da partitura interactiva (`/musicas/<x>/partitura/`) tem cabeçalho próprio e não muda.
- Não se acrescentam dados ao catálogo: usa-se o que já existe.

## O que seria um falhanço

- Um título partido a meio de uma palavra ou a sair da faixa (o que o #220 corrigiu).
- Um leitor que parece tocar a música inteira e toca 30 segundos sem o dizer.
- Uma página mais larga que o ecrã, ou acções com menos de 44 px.
- Uma música com poucos dados (sem tom, sem gravação, sem actuações) com buracos ou rótulos vazios.

## Abordagens consideradas

1. **A · Palco**: sem faixa vermelha, uma linha com Ouvir, tom e estrela e separadores fixos. A mais compacta; o Daniel não quis os separadores.
2. **C · Disco / D**: cabeçalho escuro com a capa do disco. Vistoso, mas a página da música ficava escura com o site em claro.
3. **E · Cartaz com o disco (escolhida)**: mantém o vermelho, que é a cara do site, junta o disco e o leitor e usa a barra de acções da B.

## Desenho

De cima para baixo, no telemóvel:

1. **Barra do site em vermelho.** Nas páginas de música, a barra do topo (menu, «Manual do Ensaiador», tema, pesquisa) fica vermelha com ícones brancos, colada à faixa.
2. **Faixa vermelha**, com o corte na diagonal em baixo que já existe.
   - Linha de cima: «← Músicas» à esquerda; à direita, a estrela de favorita num botão redondo de 44 px (substitui «Marcar como favorita»; `aria-pressed` e o mesmo armazenamento de hoje).
   - Ao fundo, o **tom em letras gigantes de contorno** (decorativo, `aria-hidden`), só quando a música tem tonalidade.
   - Sobrescrito com a classificação: «ORIGINAL DA TUNA», «VERSÃO», «ARRANJO», «TERCEIRA PARTE», «LAB».
   - **Título.** Mantém as regras do #220 (sem hífenes automáticos, a palavra mais comprida cabe a 320 px). Títulos curtos (até 16 caracteres e nenhuma palavra com mais de 9 letras) ficam maiores: cerca de 60 px a 390, em vez de 46.
   - **Linha de créditos** a partir da ficha, no formato «Rótulo: valor», juntando os rótulos quando o valor é igual: «Música, letra e arranjo: Gago», ou «Música: X · Letra: Y». O valor é mostrado tal como está no catálogo (há valores como «Happy Together, dos The Turtles», «Tradicional» ou «Pélvis (estrofes) / Kaga nisso (refrão)»), e uma ligação em Markdown no valor continua a ser ligação, em branco sublinhado. Sem música, letra nem arranjo, a linha não existe.
   - **Linha do disco** (só se houver gravação; a mais recente, como hoje): capa pequena desenhada com o nome e o ano do álbum e o disco a sair, «Faixa N de <álbum>» e um botão redondo de ouvir.
   - **Faixa de factos**. Os BPM têm zona própria (pedido do Daniel a 2 de dezembro): quando a ficha tem o tempo, aparece «BPM 160» logo a seguir ao tom, como quarto facto, sem tirar o lugar a nenhum dos outros (no telemóvel, quatro factos ficam em duas filas de dois). Os outros são até três, por esta ordem e só os que existirem: TOM, ESTREIA (o ano, tirado do campo `estreia`), EM PALCO («34 vezes», das actuações em festivais), DESDE (o ano da primeira actuação registada, só se não houver ESTREIA) e ÚLTIMA VEZ (o ano da última). Com um ou dois factos, ficam alinhados à esquerda nas mesmas colunas; sem nenhum, a faixa não existe.
3. **Barra de acções**: um cartão branco que pousa sobre o corte da faixa, com um ícone redondo e um rótulo por acção. As acções são as secções que a página tiver, da lista de atalhos de hoje: Cifra, Partitura interactiva («Tocar»), Por instrumento, Partitura, Áudio, Onde a tocámos («Tocámos»). «Gravações» não entra: quando há gravação, a linha do disco já a mostra. A primeira fica com o círculo escuro. Substitui a fila de atalhos.
   - Até 5 acções: uma fila, em colunas iguais. Com 6: duas filas de 3.
   - Com menos de 2 secções não há barra (regra de hoje).
   - Se a pessoa escolheu um instrumento («O instrumento que tocas») e a página tem esse painel, «Por instrumento» passa a ter o nome dele («Baixos») e leva directamente ao painel.
4. A página continua com a cifra.

### O leitor

Testado no simulador (iPhone 17e, iOS 27.2) com a API de incorporação do Spotify (`open.spotify.com/embed/iframe-api/v1`): um botão nosso põe a tocar e a API devolve posição e duração. Sem sessão no Spotify toca uma **amostra de 30 segundos**, e nesse caso a duração que a API devolve é 30 s, não a da faixa.

- Antes do primeiro toque nada do Spotify é carregado (como hoje).
- Ao tocar no botão de ouvir, a linha do disco dá lugar ao **leitor compacto do próprio Spotify** (80 px), criado pela API e a tocar. O leitor do Spotify fica à vista e intacto: é ele que mostra a capa verdadeira, a pausa e o aviso «Preview». Não se desenha uma barra de progresso nossa dentro da faixa.
- Sem JavaScript, a linha do disco é uma ligação normal «Ouvir no Spotify».
- Um leitor de cada vez: começar a gravação pára as guias que estejam a tocar, e vice-versa.

### Ao deslizar

A barra do topo já troca «Manual do Ensaiador» pelo título da música. Nas páginas de música passa a mostrar também, à direita do título, o **tom** numa pílula e, se a gravação já foi posta a tocar, um botão de **pausa/continuar** com uma linha fina de progresso por baixo da barra, alimentados pela API: a linha segue a posição e a duração que a API devolve (30 s na amostra), sem rótulo próprio na barra; o aviso «Preview» é o do leitor do Spotify. A linha vermelha de progresso de leitura que existe hoje dá lugar a esta quando há gravação a tocar.

Não há barra de acções flutuante ao deslizar: o fundo do ecrã já é da barra da cifra (transpor, tamanho, palco).

### Tablet e computador

A partir de 45em a faixa continua a ser um cartão de cantos redondos dentro da coluna de texto, como hoje, com a mesma ordem de elementos e a barra de acções pousada sobre o corte. A barra do site só fica vermelha até 76.25em (onde é a barra do telemóvel e do tablet); no computador fica como está.

### Modo escuro, impressão, movimento

- Escuro: a faixa usa o vermelho escuro de hoje; o cartão das acções usa a cor de superfície escura com texto claro.
- Impressão: a barra de acções e a linha do disco não se imprimem; o título imprime-se como hoje.
- Nenhuma animação nova além do aparecimento do leitor; respeita «reduzir movimento».

## De onde vem o tom (decidido pelo Daniel a 2 de dezembro)

Só 2 músicas têm o tom no catálogo. Usa-se o tom do catálogo quando existe, com o rótulo «TOM». Nas outras, o primeiro acorde da cifra, com o rótulo «CIFRA EM», calculado na construção do site a partir de `cifra.md` (é um palpite, não o tom verdadeiro: uma música pode começar noutro acorde, e por isso não se lhe chama tom). Sem cifra nem tom, não há tom gigante nem facto. O tom gigante ao fundo e a pílula da barra do topo usam o mesmo valor. O quadro «E · música típica» mostra o caso da cifra.

## Decisões minhas (para o Daniel corrigir)

- **Tom:** o cabeçalho mostra sempre o tom original. Transpor continua só na barra flutuante da cifra; não se acrescenta o − + ao lado do título «Cifra» que aparecia no quadro E.
- **«Por classificar»** deixa de aparecer no cabeçalho (é informação de manutenção); as outras classificações aparecem no sobrescrito.
- **Lápis de editar:** nas páginas de música sai do canto da faixa, onde passa a estar a estrela; a caixa «Encontraste um erro? Corrige-se aqui» no fim da página já leva aos ficheiros certos.
- **Capa do disco:** a capa verdadeira do álbum (pedido do Daniel a 2 de dezembro), descarregada uma vez do Spotify e guardada no site em `docs/_assets/images/discografia/` (campo `capa:` em `catalogo/discografia.yaml`), para nada do Spotify carregar antes do toque. Um álbum sem `capa:` fica com a capa desenhada (nome e ano).
- **Sem barra de acções flutuante** ao deslizar, pelas razões acima.

## Como se constrói (o que já está decidido)

- O cabeçalho continua a ser gerado em Python na construção do site (num módulo próprio, `biblioteca/capa_musica.py`, chamado em `main.py`; substitui `biblioteca/cifras.py: capa`), com os dados do catálogo, da discografia e dos festivais. O título continua a ser o primeiro `# …` da página, com a classe `musica-capa__titulo`.
- `biblioteca/pagina_musica.py` e `biblioteca/discografia.py` procuram o fim da capa com uma expressão regular; o fim da capa nova tem de continuar a ser reconhecível por um marcador estável, e os testes existentes acompanham.
- O JavaScript fica em `docs/_assets/javascripts/biblioteca.js` (favorita, leitor, nome do naipe, barra do topo) e o CSS em `extra.css`.
- Fica ao critério de quem constrói: nomes de classes, a marcação exacta, os ícones (SVG em linha, de traço, como os do site) e a divisão em funções.

## Verificação

- Testes de unidade para créditos, factos, acções (2, 4, 5 e 6 secções; música sem tom, sem gravação, sem actuações).
- Auditoria de todas as páginas de música a 320, 390, 768 e 1280 px no Chromium e a 320 e 390 px no WebKit: nenhuma mais larga que o ecrã, nenhum título partido ou a sair da faixa, alvos de toque com 44 px ou mais.
- No simulador do Xcode (iPhone e iPad): favorita, ouvir, pausa na barra do topo, acções com e sem instrumento escolhido, claro e escuro.
