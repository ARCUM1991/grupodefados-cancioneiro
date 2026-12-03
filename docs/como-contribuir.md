# Como contribuir para o Manual

O Manual está alocado num repositório do GitHub, usando as ferramentas que o GitHub disponibiliza para promover o seu desenvolvimento. Para contribuir para o Manual **é obrigatório** ter uma [conta no GitHub](https://github.com/join) e ser adicionado à equipa [@tum-ensaiadores](https://github.com/orgs/ARCUM1991/teams/tum-ensaiadores) na organização [ARCUM1991](https://github.com/ARCUM1991) no GitHub.

Para estares a par de todos os desenvolvimentos no repositório do Manual, faz `Watch` para `All Activity` no repositório (na página principal do repositório, pesquisa por `Watch` e encontrarás o botão, ao lado do botão `Fork`. Clica na seta para baixo e clica em `All Activity`).

 Aconselhamos-te também a instalares a [aplicação mobile do GitHub](https://github.com/mobile) de modo a receberes notificações dos desenvolvimentos do Manual.

Ao longo da documentação podem encontrar notas `#TODO`, que correspondem a informação imcompleta ou que tem de ser validada. Uma forma de contribuir é pesquisar no Manual pela referência `#TODO` e, caso possuam o conhecimento da informação em falta, propôr alterações no conteúdo do Manual com essa informação em falta/por validar.

## Infraestrutura do Manual

O Manual é composto por 3 componentes:

- [o manual *per si*](https://manual-ensaiador.tum.pt/): onde está reunido todo o legado de conhecimento para perpetuar. O código fonte encontra-se no [repositório do Manual](https://github.com/ARCUM1991/tum-manual-ensaiador). Cada página é escrita em [Markdown](https://docs.github.com/pt/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax).
- [GitHub Issues](https://github.com/ARCUM1991/tum-manual-ensaiador/issues): local onde se reportam problemas/acções para melhorar o Manual.
- [GitHub Discussions](https://github.com/ARCUM1991/tum-manual-ensaiador/discussions): fórum onde se discutem assuntos relacionados com a componente musical Tunae.


## Fluxo para reportar uma dúvida/ideia

!!! info "Alguns dos nodos são *link*áveis."

```mermaid

flowchart
A(Tenho uma dúvida/ideia) --> B{É relacionada
                                    com o Manual?}
B --> |Sim|C["`Vai aos **Issues**`"]
B --> |Não|D["`Vai às **Discussions**`"]
C --> E[Pesquisa se já foi reportado]
D --> E
E --> F{Encontraste
            algo relacionado?}
F --> |Sim|G[Adiciona o teu comentário
                no item encontrado]
F --> |Não|H[Cria um novo item]
click C "https://github.com/ARCUM1991/tum-manual-ensaiador/issues"
click D "https://github.com/ARCUM1991/tum-manual-ensaiador/discussions"
```

## FAQs

Respostas a questões frequentes.

### Encontrei um erro numa página: onde se corrige? { #encontrei-um-erro }

No fim de cada música e de cada festival há uma caixa "Encontraste um erro?" com as ligações para o ficheiro certo. Em resumo:

| O que está errado | Onde se corrige |
| --- | --- |
| Título, outros nomes, classificação (original, arranjo…), ficha (tom, tempo, letra, arranjo) e guias de uma música | `catalogo/musicas/<música>.yaml` |
| Cifra de uma música | `docs/musicas/<música>/cifra.md`; se a cifra veio do Cancioneiro, corrige-se no Cancioneiro e corre-se a importação (ver [Como actualizo as cifras a partir do Cancioneiro?](#como-actualizo-as-cifras-a-partir-do-cancioneiro)) |
| Notas do autor e recursos de uma música | `docs/musicas/<música>/index.md` |
| Datas, cidade, ensaiador, noites, alinhamento, vídeos e prémios de um festival | o bloco `festival:` no topo de `docs/actuacoes/festivais/<ano>/<festival>.md` |
| Nome de um prémio | `catalogo/premios.yaml` |
| Cartaz de um festival | `docs/_assets/images/posters/<ano>/` (ver [Como acrescento um cartaz de festival?](#como-acrescento-um-cartaz-de-festival)) |
| Discografia | `catalogo/discografia.yaml` |
| Percussão de uma música | `catalogo/percussao.yaml` |

Para editar precisas de acesso ao repositório da Tuna no GitHub. Se não tens, abre um *Issue* ou fala com quem mantém o manual.

### Como proponho uma alteração ao Manual?

**Caso tenhas encontrado algo de errado no Manual e sabes como corrigir**

Em cada página do Manual encontras o símbolo de edição que te reencaminha para a página do GitHub para edição do ficheiro que contém o conteúdo dessa página. Uma vez aí, faz as alterações que achas necessárias e crias a proposta de alteração (comummente conhecido como *Pull Request* ou PR). Depois, esta proposta será revista obrigatoriamente por um dos [Administradores do Manual](./sobre.md). Apenas quando aprovada por este a alteração terá efeito.

Podes encontrar mais informação na documentação do GitHub sobre [editar ficheiros](https://docs.github.com/pt/repositories/working-with-files/managing-files/editing-files#editing-files-in-your-repository) e [rever alterações proposta em pull requests] (https://docs.github.com/pt/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/reviewing-proposed-changes-in-a-pull-request).

**Não sabes como corrigir**

Verifica se já foi algo reportado nos [Issues](https://github.com/ARCUM1991/tum-manual-ensaiador/issues). Atenção que a pesquisa nos Issues, por defeito, apenas considera os que estão abertos. Para pesquisares considerando todos os Issues (abertos e fechados), remove o filtro `is:open` da barra de pesquisa. Se for algo de novo, cria um novo Issue, caso contrário comenta no Issue relevante.

### Como reporto um novo Issue no Manual?

Documentação do GitHub [AQUI](https://docs.github.com/pt/issues/tracking-your-work-with-issues/creating-an-issue).

### Como crio uma nova discussão em Discussions?

Documentação do GitHub [AQUI](https://docs.github.com/pt/discussions/quickstart#creating-a-new-discussion).

### O que é o *markdown* e como uso?

O Markdown é uma linguagem fácil de ler e de gravar para formatar texto sem formatação. Podes encontrar informações sobre a syntax [AQUI](https://docs.github.com/pt/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax).

### Como posso criar cifras para as músicas usando markdown?

Para criar as cifras para as músicas usamos a biblioteca [markdown-it-chords](https://github.com/dnotes/markdown-it-chords). Podes encontrar embaixo como fazer um caso simples, para casos mais complexos consulta a documentação no link da biblioteca.

<details>
<summary>Ver exemplo</summary>

<b>Atenção:</b> A cifra não pode estar indentada dentro da <b>div</b>, caso contrário não renderiza correctamente.

```html
<div class="chords">
São a [A]nossa inspira[D]ção

As rapa[C]ri[B7]gas [Em]

Que nos enchem de pai[A]xão

O cora[D]ção

</div>

<div class="diagrams">
Diagrama de acordes:


A[x,0,2,2,2,0] D[x,x,0,2,3,2]  C[x,3,2,0,1,0]

B7[x,2,1,2,0,2] Em[0,2,2,0,0,0]

</div>
```

HTML:
<div class="chords">

São a [A]nossa inspira[D]ção

As rapa[C]ri[B7]gas [Em]

Que nos enchem de pai[A]xão

O cora[D]ção

</div>

<div class="diagrams">
Diagrama de acordes:


A[x,0,2,2,2,0] D[x,x,0,2,3,2]  C[x,3,2,0,1,0]

B7[x,2,1,2,0,2] Em[0,2,2,0,0,0]

</div>
</details>


### Como escrevo uma cifra para ser bem lida no ensaio?

Para além dos acordes entre parêntesis rectos, a página da cifra reconhece:

- **Secções:** uma linha só em maiúsculas (por exemplo `INSTRUMENTAL` ou `REFRÃO`) aparece como título da secção.
- **Refrão:** o texto entre `<strong>` e `</strong>` fica destacado com uma barra vermelha à esquerda.
- **Tempos:** uma linha só com acordes e tracinhos (`[Gm]-- [C]-- [Dm]--`) mostra os acordes na própria linha.

Quem lê pode depois transpor o tom, aumentar a letra e usar o modo palco, com o ecrã sempre ligado.

Escreve os acordes na grafia que a página reconhece: `Cmaj7` (e não `C7M` ou `C7+`), `E°7` ou `Edim7` (e não `Eº7`), `A(#5)` (e não `A5+`) e `G/D` para o baixo.

As cifras que vieram do Cancioneiro da Tuna têm a letra completa, excepto nas músicas cuja letra é de autores de fora da Tuna e ainda está protegida (por exemplo Carlos Tê, Chico Buarque ou Alexandre O'Neill): nessas ficam só os acordes, linha a linha, porque o site é público. Mencionar o autor não chega; publicar a letra precisa de autorização de quem a escreveu.

### Como actualizo as cifras a partir do Cancioneiro?

As cifras de quase todas as músicas vêm do Cancioneiro da Tuna (Google Docs). Quando o Cancioneiro mudar, corre na raiz do repositório:

```bash
python -m biblioteca.cancioneiro --ver   # mostra o que mudaria, sem escrever nada
python -m biblioteca.cancioneiro         # descarrega o Cancioneiro e reescreve as cifras
```

- Todas as músicas ficam com a letra completa, como no Cancioneiro (`letra_completa: todas` em `catalogo/cancioneiro.yaml`). Para limitar, troca `todas` por uma lista de músicas: as que não estiverem na lista ficam só com os acordes.
- Cada cifra gerada começa com uma linha `<!-- Gerada a partir do Cancioneiro … -->`. **Se corrigires uma cifra à mão, apaga essa linha**: a partir daí o comando deixa-a como está.
- O comando avisa das músicas que estão no Cancioneiro mas ainda não têm página no manual, e das que não têm acordes.

### Como ponho um vídeo do YouTube numa página?

Em vez de colar o código de incorporação do YouTube, usa:

```html
<div class="video-youtube" data-id="IDENTIFICADOR"><a href="https://www.youtube.com/watch?v=IDENTIFICADOR">Ver o vídeo no YouTube</a></div>
```

O identificador é a parte depois de `watch?v=` no endereço do vídeo. A página mostra a imagem do vídeo e só carrega o leitor do YouTube quando alguém carrega em reproduzir. Depois corre `python tools/capas_youtube.py`, que guarda a imagem do vídeo no próprio site, em duas larguras.

### Como ponho uma música do Spotify numa página?

Em vez de colar o código de incorporação do Spotify, usa:

```html
<div class="spotify" data-tipo="track" data-id="IDENTIFICADOR"><a href="https://open.spotify.com/track/IDENTIFICADOR">Ouvir no Spotify</a></div>
```

O identificador é a parte depois de `track/` no endereço da música (para um álbum ou uma lista, usa `album` ou `playlist` em `data-tipo` e no endereço). A página mostra um cartão com o nome da música e só carrega o leitor do Spotify quando alguém carrega em ouvir.

### Como acrescento um festival?

Cria `docs/actuacoes/festivais/<ano>/<festival>.md` e põe os dados no topo; a ficha, as noites, os vídeos, o alinhamento e os prémios aparecem sozinhos. No corpo fica só o título, o cartaz e o que for texto (notas, retrospectiva do ensaiador, fotografias):

{% raw %}
```markdown
---
festival:
  nome: XVI Ciclone - Festival Internacional de Tunas Cidade de Angra do Heroísmo
  cidade: Angra do Heroísmo, Açores
  datas: 18 a 21 de Abril de 2024
  organizadora: TUSA - Tuna Universitas Scientiarum Agrariarum
  organizadora_url: https://www.facebook.com/tusaacores
  ensaiador: [Farruco, Benigni]
  premios: [Melhor Porta-Estandarte, Tuna Mais Tuna (Prémio Mestre Tuso)]
  noites:
    - nome: Noite de Espectáculo (Sábado)
      data: 2024-04-20
      local: Teatro Angrense
      video: t_f_LmjFqFI
      alinhamento:
        - {musica: alborada-minhota, t: 18}
        - {musica: sonho, t: 119}
---

# XVI Ciclone - Festival Internacional de Tunas Cidade de Angra do Heroísmo (2024)

<figure markdown class="cartaz">
![Cartaz do XVI Ciclone (2024)]({{ image_poster_dir }}/2024/xvi-ciclone.jpg){width=500}
</figure>
```
{% endraw %}

- **Músicas do alinhamento:** usa o nome da pasta da música (`sonho`, `adeus-e-sempre-adeus`); `t` é o segundo do vídeo da noite em que a música começa. Um medley é `{musica: [nem-as-paredes-confesso, adeus-e-sempre-adeus]}`; o que não tem página vai com `{titulo: Nome}`.
- **Prémios:** usa os nomes de `catalogo/premios.yaml`; um pormenor vai entre parênteses. `premios: []` quer dizer nenhum prémio; sem `premios`, não se sabe. Extra-concurso é `participacao: extra-concurso`.
- **O que não se sabe, não se escreve.** O build lista os festivais com dados por rever (datas de outro ano, músicas ou prémios desconhecidos).
- **O que falta confirmar** vai em `por_confirmar:` (uma frase ou uma lista), por exemplo `por_confirmar: O cartaz não tem o ano; 2026 foi deduzido.` Não aparece na página: o build mostra-o na lista dos dados por rever.

O festival entra sozinho na tabela de todos os festivais, no [palmarés](./actuacoes/festivais/premios.md) e no "Onde a tocámos" de cada música. Falta só acrescentá-lo à lista do ano em `<ano>/index.md`.

### Como acrescento um cartaz de festival?

Põe o cartaz em `docs/_assets/images/posters/<ano>/` e corre `tools/miniaturas_cartazes.sh` (macOS) para criar a miniatura usada na grelha dos festivais. Sem miniatura, a grelha usa o cartaz original, que é mais pesado.

### Como posso *tag*ar alguém?

Em qualquer componente do Manual é possível *tag*ar um tuno através do do seu GitHub ID. Na página [Sobre](./sobre.md#colaboradores) podes encontrar os GitHub IDs para cada tuno que tem acesso ao repositório do Manual.

[Exemplo onde o Gago *tag*ou o Loreal](https://github.com/ARCUM1991/tum-manual-ensaiador/discussions/41#discussion-6151968).

### Como é que o material de uma música chega ao Manual?

As partituras, guias, áudios e vídeos não estão no repositório: estão num armazenamento próprio (Azure) e o Manual mostra-os na página de cada música. O que diz que ficheiros cada música tem é o **catálogo**, na pasta `catalogo/` do repositório, com um ficheiro por música (`catalogo/musicas/<música>.yaml`).

Cada página de música começa sempre da mesma maneira:

{% raw %}
```markdown
# Nome da Música

{{ ficha() }}

{{ material() }}

## Letra

## Notas
```
{% endraw %}

- `ficha()` mostra o estado e a estreia, tal como estão no catálogo. A tonalidade, o tempo (os BPM) e os autores aparecem no cabeçalho da página, que é gerado a partir do catálogo: não se escrevem na página.
- `material()` mostra a partitura, os áudios e as guias por instrumento, com leitor na própria página.
- A letra, as notas e as histórias escrevem-se por baixo, à mão. A cifra fica num ficheiro `cifra.md` ao lado e aparece no topo da página da música, antes da ficha e do material (não é uma página à parte).
- Uma música sem letra no manual (nem na cifra, nem escrita em «Letra») mostra «Ainda não temos a letra desta música», com a ligação para a escrever, e aparece em «Letras em falta» no [Estado da biblioteca](musicas/estado.md). A letra escreve-se por baixo de `## Letra`, entre ` ``` `. Como nas cifras, a letra de autores de fora da Tuna só se publica com autorização de quem a escreveu.
- As músicas sem letra (instrumentais) marcam-se com `instrumental: true` no ficheiro da música em `catalogo/musicas/`: deixam de pedir a letra e saem da lista.

Para corrigir um título, a voz de uma guia ou o estado de uma música (`repertorio`, `arquivo`, `labs`, `por-classificar`), edita-se o ficheiro da música no catálogo e propõe-se a alteração, como em qualquer outra página.

A **classificação** (`classificacao:` no ficheiro da música) diz de onde vem a música:

- `original`: música e letra da Tuna.
- `arranjo`: música de outro autor com letra ou arranjo da Tuna.
- `versao`: música de outro artista, tocada pela Tuna.
- `terceira-parte`: música de convívio, do cancioneiro da 3.ª parte; não vai a palco.
- `lab`: em experiência, ainda não é repertório.

Sem `classificacao`, a música aparece como «Por classificar».

### Como ponho uma partitura interactiva numa música? { #partitura-interactiva }

A partitura interactiva é uma página da música (`musicas/<música>/partitura/`) onde a partitura toca no browser. Cada instrumento é uma pista: vê-se sozinha ou com outras, ouve-se sozinha, com todas ou tira-se (para tocar por cima), e as cordas aparecem em partitura e tablatura (ou só numa delas). Dá para abrandar, repetir um trecho, ligar o metrónomo e a contagem de entrada, e imprimir só a parte que está à vista.

«Partilhar» copia uma ligação que abre a página tal como está. Um ensaiador pode mandar, por exemplo, «bandolins, compassos 12 a 16, a 80%»:

```text
…/musicas/bacchanalia/partitura/?ver=bandolim,bandolim-2&vel=80&compassos=12-16
```

| Na ligação | O que faz |
|---|---|
| `ver=bandolim,violino` ou `ver=todos` | pistas à vista |
| `modo=partitura` ou `modo=tab` | cordas só em partitura, ou só em tablatura (sem isto, as duas) |
| `ouvir=so` ou `ouvir=sem` | ouvir só o que se vê, ou tudo menos o que se vê |
| `solo=…`, `mudo=…`, `vol=guitarra:40` | mistura feita à mão e volumes |
| `vel=80` | velocidade, em percentagem |
| `compassos=12-16` | trecho a repetir |
| `metro=1`, `contagem=1` | metrónomo e contagem de entrada |

1. No MuseScore, exporta a partitura completa para MusicXML (*Ficheiro › Exportar › MusicXML*), com **uma pauta por instrumento**. Para um instrumento ter tablatura, acrescenta-lhe no MuseScore uma pauta de tablatura ligada, com a afinação certa.
2. Ingere o ficheiro como qualquer outro material (pergunta seguinte).
3. No ficheiro da música no catálogo, aponta `partitura_interactiva` para esse ficheiro:

    ```yaml
    partitura_interactiva: musicas/bacchanalia/partitura/bachannalia.xml
    ```

A página é gerada no build; não se cria nenhum ficheiro em `docs/`. Servem MusicXML (`.musicxml`, `.xml`, `.mxl`) e Guitar Pro. Tanto faz se o MusicXML vem do MuseScore ou do Sibelius: os do Sibelius vêm sem o som de cada instrumento, e o leitor dá-lho pelo nome da parte (por isso convém que as partes tenham nomes de instrumentos). O som é sintetizado (sons MIDI genéricos): serve para estudar as notas e as entradas, não substitui as guias gravadas.

### Como ingiro o material de uma música?

A ingestão traz os ficheiros da Drive para o armazenamento e regista-os no catálogo. Faz-se no computador de quem tem acesso de escrita ao armazenamento (sessão iniciada com `az login`), a partir da raiz do repositório:

```bash
python -m biblioteca ingerir essencia
```

Sem mais argumentos, ingere todas as pastas da Drive listadas em `drive:` no catálogo dessa música. Também se pode indicar só algumas (`python -m biblioteca ingerir essencia "Partituras/Essência"`), ou uma pasta do disco (`--local PASTA --como "GUIAS/Bandolim/Essência"`).

O comando mostra primeiro uma **proposta** (para cada ficheiro: tipo, instrumento, título e destino) e só carrega depois de confirmares. Ficheiros com conteúdo repetido são ignorados, e um ficheiro já carregado nunca é substituído: uma versão nova entra com nome novo.

No fim ficam alterações em `catalogo/musicas/<música>.yaml` (e a página, se ainda não existia). Revê os títulos, acerta o que for preciso e abre um *Pull Request*.

Outros comandos:

| Comando | Para quê |
|---|---|
| `python -m biblioteca validar` | Confirma que o catálogo está bem formado (corre também no CI). |
| `python -m biblioteca inventario` | Procura na Drive músicas e pastas novas; com `--escrever`, acrescenta-as ao catálogo. |
| `python -m biblioteca verificar` | Compara o catálogo com o armazenamento, nos dois sentidos. |
| `python -m biblioteca enviar PASTA` | Envia de uma pasta local o que o catálogo refere e ainda falta no armazenamento. |

Para experimentar sem tocar no Azure, define `BIBLIOTECA_ARMAZENAMENTO_LOCAL=.biblioteca-local` antes de ingerir: os ficheiros vão para essa pasta (ignorada pelo git).
