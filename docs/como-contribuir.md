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


### Como posso *tag*ar alguém?

Em qualquer componente do Manual é possível *tag*ar um tuno através do do seu GitHub ID. Na página [Equipa](./equipa.md) podes encontrar os GitHub IDs para cada tuno que tem acesso ao repositório do Manual.

[Exemplo onde o Gago *tag*ou o Loreal](https://github.com/ARCUM1991/tum-manual-ensaiador/discussions/41#discussion-6151968).
