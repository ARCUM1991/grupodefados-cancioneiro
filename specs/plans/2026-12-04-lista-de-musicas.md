# Lista de músicas nova: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Trocar a página Músicas (`/musicas/`) pela estante nova: faixa vermelha com as capas dos discos, procura sempre à mão, ordenação («Mais tocadas», «Por tom», «A–Z») e um quadrado colorido por música.

**Architecture:** Um módulo novo, `biblioteca/lista_musicas.py`, gera o HTML na construção do site a partir de uma lista de `Entrada` (uma por música) que `main.py` monta com as funções que o cabeçalho da música já usa. As três ordenações vêm construídas na página e o CSS mostra uma só, escolhida antes de a página se desenhar por um script de uma linha no `<head>`. Um JavaScript novo (`listaDeMusicas`, em `biblioteca.js`) trata da procura, dos tipos, da ordenação e do atalho «/»; o `filtroDeMusicas` actual fica só para a lista dos festivais.

**Tech Stack:** MkDocs 1.6 + Material 9.8 (`navigation.instant`), Python 3.13 com pytest, CSS e JavaScript simples, Playwright e o simulador do Xcode para verificar.

**Spec:** `specs/2026-12-04-lista-de-musicas-design.md`. Tela: https://claude.ai/artifact/9Bx7mnbP2SQiqu5XtyQVrS (quadros «B + C · telemóvel», «B + C · computador», «3 · Capas dos discos», «3 · Capas dos discos, computador»).

## Global Constraints

- Texto, comentários e commits em português de Portugal, no estilo do repositório («Assunto: frase curta»); commits acabam com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- O primeiro elemento de `docs/musicas/index.md` continua a ser `# Músicas` (o MkDocs tira daí o título).
- A lista dos festivais (`festivais_dados.tabela`, classe `filtro-musicas`, função `filtroDeMusicas`) não muda e continua a funcionar.
- Alvos de toque com 44 px ou mais; nenhuma página mais larga que o ecrã de 320 a 1280 px; texto dos quadrados com contraste de 4,5:1 (rótulos pequenos incluídos).
- Cores do site: `--tum-vermelho` #c8102e, `--tum-vermelho-escuro` #a50d26, `--tum-tinta` #16181d, `--tum-linha`, `--tum-fundo-suave`, letra `--tum-letra`.
- Fora do índice de pesquisa do site (`data-search-exclude`).
- Sem dependências novas. Push e merge só quando o Daniel pedir.

## Review Focus

1. **Procura por um nome alternativo ou com acentos** («nem as paredes» encontra «Nem às paredes confesso»; «surdato» encontra «'O surdato 'nnammurato»). Teste em `procura` (Tarefa 1) e na Tarefa 4.
2. **Navegar dentro do site e voltar a Músicas** (`navigation.instant`): a ordem escolhida, a procura e os tipos continuam a funcionar e o «/» não fica ligado a outras páginas. Verificação na Tarefa 4.
3. **Ordem lembrada sem salto**: quem escolheu «Por tom» abre a página já em «Por tom», sem ver «Mais tocadas» primeiro. Verificação na Tarefa 4.
4. **Música sem página** (só no catálogo): o quadrado aparece, mas não é ligação. Teste na Tarefa 1.
5. **Lista dos festivais**: procura e décadas como hoje. Verificação na Tarefa 5.

---

### Task 1: O módulo da lista

**Files:**
- Create: `biblioteca/lista_musicas.py`, `tests/test_lista_musicas.py`

**Interfaces:**
- Produces:

```python
@dataclass
class Entrada:
    slug: str
    titulo: str
    nomes: list[str]          # nomes alternativos
    tipo: str                 # "original" | "arranjo" | "versao" | "terceira-parte" | "lab" | ""
    tom: str = ""             # legível ("B♭m"), do catálogo ou da cifra
    palco: int = 0            # vezes em palco
    ultima: int = 0           # ano da última vez em palco (0 se nunca)
    guias: int = 0            # instrumentos com guia
    cifra: bool = False
    capa: str = ""            # endereço da capa do álbum da gravação mais recente
    url: str = ""             # endereço da página da música ("" se não tem página)

ORDENS = ("palco", "tom", "az")
def procura(e: Entrada) -> str                                   # texto para o data-procura
def meta(e: Entrada) -> str                                      # linha de baixo do quadrado
def seccoes(entradas: list[Entrada], ordem: str) -> list[tuple[str, list[Entrada]]]
def numeros(entradas: list[Entrada]) -> tuple[int, int, int]     # (no manual, em palco, com cifra)
def pagina(entradas: list[Entrada], capas: list[str]) -> str     # o HTML depois do "# Músicas"
```

- [ ] **Step 1: Testes que falham** (`tests/test_lista_musicas.py`)

```python
from biblioteca import lista_musicas as lm

E = lm.Entrada
MS = [
    E("sonho", "Sonho", [], "arranjo", tom="Em", palco=31, ultima=2024, guias=7, cifra=True, capa="/c/e.webp", url="/m/sonho/"),
    E("boemia", "Boémia", [], "original", tom="D", palco=35, ultima=2023, cifra=True, url="/m/boemia/"),
    E("beijinho", "Beijinho", [], "", tom="D", cifra=True, url="/m/beijinho/"),
    E("canon-d", "Canon D", [], "versao", url="/m/canon-d/"),
    E("surdato", "'O surdato 'nnammurato", ["O' Surdato Innamurato"], "versao", url=""),
]

def test_procura_sem_acentos_e_com_outros_nomes():
    assert lm.procura(MS[1]) == "boemia"
    assert lm.procura(MS[4]) == "o surdato nnammurato o surdato innamurato"

def test_meta():
    assert lm.meta(MS[0]) == "31× em palco · 2024"
    assert lm.meta(MS[2]) == "cifra"
    assert lm.meta(E("x", "X", [], "", guias=1)) == "1 guia"
    assert lm.meta(E("x", "X", [], "", cifra=True, guias=4)) == "cifra · 4 guias"
    assert lm.meta(MS[3]) == "por preparar"

def test_seccoes_mais_tocadas():
    s = lm.seccoes(MS, "palco")
    assert [t for t, _ in s] == ["Já foram a palco", "Ainda não foram a palco"]
    assert [e.slug for e in s[0][1]] == ["boemia", "sonho"]
    assert [e.slug for e in s[1][1]] == ["beijinho", "canon-d", "surdato"]   # A–Z sem acentos nem pontuação

def test_seccoes_por_tom():
    s = lm.seccoes(MS, "tom")
    assert [t for t, _ in s] == ["Em D", "Em Em", "Sem tom nem cifra"]       # mais músicas primeiro; sem tom no fim
    assert [e.slug for e in s[0][1]] == ["beijinho", "boemia"]

def test_seccoes_az_e_numeros():
    assert [(t, [e.slug for e in es]) for t, es in lm.seccoes(MS, "az")] == [
        ("De A a Z", ["beijinho", "boemia", "canon-d", "surdato", "sonho"])]
    assert lm.numeros(MS) == (5, 2, 3)

def test_pagina():
    html = lm.pagina(MS, ["/c/k.webp", "/c/t.webp", "/c/e.webp"])
    assert html.count('class="lista-musicas__vista"') == 3
    assert '<div class="lista-musicas__vista" data-ordem="palco">' in html
    assert html.count('data-procura="boemia"') == 3                         # um quadrado por ordem
    assert ('<a class="lista-musicas__quadrado" data-tipo="original" data-procura="boemia" href="/m/boemia/">') in html
    assert '<div class="lista-musicas__quadrado" data-tipo="versao" data-procura="o surdato' in html   # sem página: não é ligação
    assert '<span class="lista-musicas__tom" aria-hidden="true">D</span>' in html
    assert '<img class="lista-musicas__capa sem-lightbox" src="/c/e.webp" alt="" width="28" height="28">' in html
    assert html.count('class="lista-musicas__leque') == 1 and html.count("<img") == 3 * 1 + 3   # leque + capa do Sonho em cada ordem
    assert "<dt>No manual</dt><dd>5</dd>" in html and "<dt>Em palco</dt><dd>2</dd>" in html and "<dt>Com cifra</dt><dd>3</dd>" in html
    assert 'aria-hidden="true">5</span>' in html                           # o número gigante de contorno
    assert html.count('type="search"') == 2                                 # faixa (computador) e barra (telemóvel)
    for k in ("palco", "tom", "az"):
        assert f'data-ordem="{k}" aria-pressed=' in html
    assert 'data-tipo="" aria-pressed="true">Todas' in html
    assert 'data-tipo="sem" ' in html and 'data-descricao="Música e letra da Tuna."' in html
    assert 'class="lista-musicas" data-search-exclude' in html
    assert "<h2>Já foram a palco <small>2 músicas</small></h2>" in html
```

- [ ] **Step 2:** `pytest tests/test_lista_musicas.py -q` → FAIL (`ImportError`).

- [ ] **Step 3: Implementar `biblioteca/lista_musicas.py`.**
  - `procura`: `navegacao.sem_acentos` de cada nome (título e alternativos), juntos por um espaço.
  - Ordenação A–Z: chave `navegacao.sem_acentos(titulo)`.
  - `seccoes`, títulos exactos: «Já foram a palco» (palco desc, empate A–Z), «Ainda não foram a palco» (A–Z); por tom: `f"Em {tom}"` por número de músicas desc, empate pelo nome do tom, «Sem tom nem cifra» no fim; «De A a Z». Secções vazias não entram.
  - `pagina`, por esta ordem: `<div class="lista-musicas" data-search-exclude>`; a faixa (`<p class="lista-musicas__sobre">REPERTÓRIO DA TUNA</p>`, o número gigante, o leque `<div class="lista-musicas__leque" aria-hidden="true">` com uma `<img ... alt="">` por capa, os números em `<dl class="lista-musicas__numeros">`, e a procura grande `<input type="search" class="lista-musicas__procura lista-musicas__procura--faixa">`); a barra presa `<div class="lista-musicas__barra">` com a outra procura (`--barra`), a ordenação (`<div role="group" aria-label="Ordenar">` com um `<button type="button" data-ordem="…" aria-pressed="…">` por ordem: «Mais tocadas», «Por tom», «A–Z»; `palco` com `aria-pressed="true"`) e os tipos (`<div role="group" aria-label="Tipo">`: Todas, Originais, Arranjos, Versões, 3.ª parte, Lab, Sem tipo, com `data-tipo` = chave ou `sem`, `data-descricao` de `render.CLASSIFICACAO_DESCRICAO` / `render.DESCRICAO_POR_CLASSIFICAR`, um `<span class="lista-musicas__cor" aria-hidden="true">` e `<small>` com a contagem); `<p class="lista-musicas__descricao" aria-live="polite" hidden></p>`; uma `<div class="lista-musicas__vista" data-ordem="…">` por ordem, cada secção `<section class="lista-musicas__seccao"><h2>Título <small>N músicas</small></h2><div class="lista-musicas__grelha">…</div></section>`; `<p class="lista-musicas__vazio" hidden>Nenhuma música com esse nome. Experimenta outro nome ou escolhe «Todas».</p>`.
  - Quadrado: `<a|div class="lista-musicas__quadrado" data-tipo="<tipo ou sem>" data-procura="…" [href]>` com `lista-musicas__tom` (só com tom, `aria-hidden`), `lista-musicas__tipo` (ORIGINAL, ARRANJO, VERSÃO, 3.ª PARTE, LAB, SEM TIPO), `lista-musicas__nome`, `lista-musicas__meta` e, com capa, a `<img class="lista-musicas__capa sem-lightbox" … width="28" height="28">`. Tudo escapado com `html.escape`.
  - O HTML é uma só linha por bloco, sem linhas em branco no meio (o Markdown não o pode partir).

- [ ] **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5: Commit** — `Músicas: módulo da lista nova (estante, ordenações e números)`.

### Task 2: Ligar no site

**Files:**
- Modify: `main.py:116-119` (macro `indice_musicas`), `docs/musicas/index.md`, `biblioteca/render.py:475-557` (apagar `indice_musicas`), `tests/test_render.py:140-151,167-190` (apagar os testes dele)

**Interfaces:**
- Consumes: Tarefa 1; `capa_musica.tom(ficha, cifra_md)`, `festivais_dados.anos_em_palco(slug, festivais)`, `discografia.gravacoes(albuns, slug)`, `cifras.ficheiro/tem_cifra`, `url_pagina(raiz_site, pagina)` (já em `render`).

- [ ] **Step 1:** A macro passa a montar uma `Entrada` por música do catálogo (ordem não importa) e devolver `lista_musicas.pagina(entradas, capas)`: `capas` = `f"{base_path}/_assets/images/{a.capa}"` de cada álbum da discografia com `capa`, do mais antigo para o mais recente; `capa` de cada entrada = a do álbum de `gravacoes(...)[0]`; `url` = `url_pagina(...)` se `m.pagina` estiver em `ctx.paginas`, senão `""`; `guias` = instrumentos distintos com guia. Os festivais vêm de `_FESTIVAIS["lista"]` quando existe (definido mais abaixo no `define_env`: chamar dentro da macro, não fora).
- [ ] **Step 2:** `docs/musicas/index.md` fica só com `# Músicas { .lista-musicas__titulo }` e `{{ indice_musicas() }}` (sai o parágrafo).
- [ ] **Step 3:** Apagar `render.indice_musicas` e os dois testes dele; `pytest -q` → PASS.
- [ ] **Step 4:** `mkdocs build --strict` passa; no `site/musicas/index.html`: `<title>` começa por «Músicas», 3 `lista-musicas__vista`, 87 × 3 quadrados, «No manual» 87.
- [ ] **Step 5: Commit** — `Músicas: a página passa a usar a lista nova`.

### Task 3: CSS

**Files:**
- Modify: `docs/_assets/stylesheets/extra.css` — apagar os blocos `.estante*` (~302-381, ~818-851 e as menções em ~3420 e no foco) e acrescentar o bloco «Página Músicas».

- [ ] **Step 1: Escrever o CSS**, pelos quadros da tela (medidas a 390 e 1440 px):
  - **Faixa:** o `h1.lista-musicas__titulo` e a faixa vermelhos, encostados, como `.musica-capa__titulo` (margens negativas no telemóvel, cartão de cantos de 1rem a partir de 45em). Sobrescrito 11.5px/600, `letter-spacing: .12em`. Título `clamp(2.2rem, 11vw, 3.2rem)`. Número gigante: contorno branco a 22%, `font-size` ~200px no telemóvel e ~360px no computador, `aria-hidden`, cortado pela faixa. Leque: três capas de 84px (telemóvel, canto superior direito) e 150-160px (computador, entre o título e os números), rodadas −12°, −2°, +10°, com sombra. Números como os factos do cabeçalho da música (filete branco, `dt` 10.5px, `dd` 24px/34px).
  - **Procura:** `--faixa` só a partir de 60em (56px, branca, sombra, com «/» à direita); `--barra` só abaixo de 60em (46px, fundo `--tum-fundo-suave`).
  - **Barra presa:** `position: sticky; top: 0` (abaixo do cabeçalho do site), fundo branco, filete em baixo. Ordenação em pastilha (`grid` de 3 colunas no telemóvel; em linha no computador), botões com 44px de altura, o premido branco com texto vermelho. Tipos: botões de 44px; no telemóvel numa fila que desliza (`overflow-x: auto`), no computador à direita com `flex-wrap`.
  - **Vistas:** `.lista-musicas__vista` escondida; mostrar a de `html[data-ordem-musicas="…"]`, e a `palco` quando o atributo falta ou é inválido.
  - **Quadrados:** grelha `repeat(2, minmax(0,1fr))` no telemóvel, `repeat(auto-fill, minmax(176px, 1fr))` a partir de 45em, `gap` 10/14px; `aspect-ratio: 1`; cores por `data-tipo`: original #c8102e/branco, arranjo #16181d/branco, versao #fff/#16181d com filete, terceira-parte #f2c14e/#16181d, lab #2b6cb0/branco, sem #e6e7ec/#16181d; o tom em contorno (branco ou tinta a ~16-32%); a capa no canto de baixo à direita.
  - **Escuro:** faixa `--tum-vermelho-escuro`; versão `#262932`/texto claro; sem tipo `#2c2f38`/texto claro.
  - **Barra do site vermelha** nesta página até 76.234375em: juntar `.lista-musicas__titulo` ao seletor que já existe para `.musica-capa__titulo`.
  - **Impressão:** sem faixa colorida, sem barra, sem leque; quadrados como lista simples.
- [ ] **Step 2: Medir** com Playwright (WebKit 320/390, Chromium 768/1280): sem largura a mais, alvos ≥44px, nomes dentro dos quadrados (`scrollWidth <= clientWidth`), contraste ≥4,5:1 do `lista-musicas__tipo` e `__meta` em cada cor (claro e escuro).
- [ ] **Step 3: Commit** — `Músicas: desenho da estante, da faixa com as capas e da barra presa`.

### Task 4: JavaScript

**Files:**
- Modify: `docs/_assets/javascripts/biblioteca.js` (função nova `listaDeMusicas(el)` e a ligação em `preparar`), `overrides/main.html` (script no `<head>`)

- [ ] **Step 1: `<head>`**, a seguir ao script `tem-js`: lê `localStorage["tum-musicas-ordem"]` (com `try`) e, se for `tom` ou `az`, põe `document.documentElement.dataset.ordemMusicas`.
- [ ] **Step 2: `listaDeMusicas(el)`**, chamada em `preparar` para `.lista-musicas:not([data-ligado])`:
  - **Ordenação:** o botão premido é o de `dataset.ordemMusicas || "palco"`; ao carregar, muda o atributo do `<html>`, grava a escolha e actualiza `aria-pressed`.
  - **Procura:** as duas caixas ficam iguais (escrever numa copia para a outra); termos com `semAcentos` (já existe), todos têm de estar em `data-procura`.
  - **Tipos:** como hoje (`aria-pressed`, a descrição por baixo); `sem` = sem tipo.
  - **Aplicar:** esconde os quadrados que não passam nas três vistas, esconde secções sem quadrados à vista, actualiza o `<small>` de cada secção («1 música» / «N músicas») e mostra `lista-musicas__vazio` quando a vista actual fica vazia.
  - **Atalho «/»:** um só `keydown` em `document` em fase de captura, registado uma vez; se houver `.lista-musicas` na página, o foco não estiver num campo de texto e a tecla for «/», impede o tema de abrir a pesquisa e foca a procura visível.
- [ ] **Step 3: Verificar** com Playwright no site construído (WebKit e Chromium, 390 e 1280): «nem as paredes» e «surdato» encontram a música; tipo + procura juntos; secções vazias somem e voltam; «Por tom» e recarregar abre em «Por tom» sem passar por «Mais tocadas» (ler a vista visível no primeiro `DOMContentLoaded`); «/» foca a procura em `/musicas/` e abre a pesquisa do site noutra página; ir de Músicas a uma música e voltar pela navegação do site mantém tudo a funcionar; sem erros de JavaScript.
- [ ] **Step 4: Commit** — `Músicas: procura, tipos e ordem lembrada na lista nova`.

### Task 5: Verificação completa e PR

- [ ] **Step 1:** `pytest -q` e `mkdocs build --strict`.
- [ ] **Step 2:** Auditoria de todas as páginas (Chromium 320/390/768/1280, WebKit 320/390): nenhuma mais larga que o ecrã, sem erros de JavaScript.
- [ ] **Step 3:** Lista dos festivais (`/actuacoes/festivais/`): procura «ciclone» e o botão de uma década filtram como antes.
- [ ] **Step 4:** Simulador do Xcode, iPhone e iPad, claro e escuro: comparar com os quadros da tela; barra do Safari não fica tingida depois de usar o menu.
- [ ] **Step 5:** Revisão independente do ramo, correcções, e PR com capturas; o merge espera pelo Daniel.
