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

### Como proponho uma alteração ao Manual?

**Caso tenhas encontrado algo de errado no Manual e sabes como corrigir**

Em cada página do Manual encontras o símbolo de edição que te reencaminha para a página do GitHub para edição do ficheiro que contém o conteúdo dessa página. Uma vez aí, faz as alterações que achas necessárias e crias a proposta de alteração (comummente conhecido como *Pull Request* ou PR). Depois, esta proposta será revista obrigatoriamente por um dos [Administradores do Manual](./equipa.md). Apenas quando aprovada por este a alteração terá efeito.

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

Quem lê pode depois transpor o tom, aumentar a letra e pôr a cifra a rolar sozinha, com o ecrã sempre ligado.

Escreve os acordes na grafia que a página reconhece: `Cmaj7` (e não `C7M` ou `C7+`), `E°7` ou `Edim7` (e não `Eº7`), `A(#5)` (e não `A5+`) e `G/D` para o baixo.

As cifras que vieram do Cancioneiro da Tuna têm a letra completa só nas músicas da Tuna e nas que já estão em domínio público. Nas outras ficam só os acordes, linha a linha, porque o site é público e a letra tem direitos de autor. Se souberes que uma música é da Tuna, acrescenta a letra.

### Como actualizo as cifras a partir do Cancioneiro?

As cifras de quase todas as músicas vêm do Cancioneiro da Tuna (Google Docs). Quando o Cancioneiro mudar, corre na raiz do repositório:

```bash
python -m biblioteca.cancioneiro --ver   # mostra o que mudaria, sem escrever nada
python -m biblioteca.cancioneiro         # descarrega o Cancioneiro e reescreve as cifras
```

- As músicas com letra da Tuna ou em domínio público ficam com a letra completa; as outras, só com os acordes. A lista está em `catalogo/cancioneiro.yaml`: para passar uma música a letra completa, acrescenta-a a `letra_completa`.
- Cada cifra gerada começa com uma linha `<!-- Gerada a partir do Cancioneiro … -->`. **Se corrigires uma cifra à mão, apaga essa linha**: a partir daí o comando deixa-a como está.
- O comando avisa das músicas que estão no Cancioneiro mas ainda não têm página no manual, e das que não têm acordes.

### Como ponho um vídeo do YouTube numa página?

Em vez de colar o código de incorporação do YouTube, usa:

```html
<div class="video-youtube" data-id="IDENTIFICADOR"><a href="https://www.youtube.com/watch?v=IDENTIFICADOR">Ver o vídeo no YouTube</a></div>
```

O identificador é a parte depois de `watch?v=` no endereço do vídeo. A página mostra a imagem do vídeo e só carrega o leitor do YouTube quando alguém carrega em reproduzir. Depois corre `tools/capas_youtube.sh`, que guarda a imagem do vídeo no próprio site.

### Como ponho uma música do Spotify numa página?

Em vez de colar o código de incorporação do Spotify, usa:

```html
<div class="spotify" data-tipo="track" data-id="IDENTIFICADOR"><a href="https://open.spotify.com/track/IDENTIFICADOR">Ouvir no Spotify</a></div>
```

O identificador é a parte depois de `track/` no endereço da música (para um álbum ou uma lista, usa `album` ou `playlist` em `data-tipo` e no endereço). A página mostra um cartão com o nome da música e só carrega o leitor do Spotify quando alguém carrega em ouvir.

### Como acrescento um cartaz de festival?

Põe o cartaz em `docs/_assets/images/posters/<ano>/` e corre `tools/miniaturas_cartazes.sh` (macOS) para criar a miniatura usada na grelha dos festivais. Sem miniatura, a grelha usa o cartaz original, que é mais pesado.

### Como posso *tag*ar alguém?

Em qualquer componente do Manual é possível *tag*ar um tuno através do do seu GitHub ID. Na página [Equipa](./equipa.md) podes encontrar os GitHub IDs para cada tuno que tem acesso ao repositório do Manual.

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

- `ficha()` mostra o estado, a tonalidade, o tempo, os autores e a estreia, tal como estão no catálogo.
- `material()` mostra a partitura, os áudios e as guias por instrumento, com leitor na própria página.
- A letra, as notas e as histórias escrevem-se por baixo, à mão. A cifra fica num ficheiro `cifra.md` ao lado.

Para corrigir um título, a voz de uma guia ou o estado de uma música (`repertorio`, `arquivo`, `labs`, `por-classificar`), edita-se o ficheiro da música no catálogo e propõe-se a alteração, como em qualquer outra página.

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
