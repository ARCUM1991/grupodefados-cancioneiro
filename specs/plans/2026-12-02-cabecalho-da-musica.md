# Cabeçalho novo da página da música: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Substituir a faixa vermelha, a estrela, os atalhos e o cartão do Spotify da página da música pelo cabeçalho da proposta E: faixa vermelha com tom gigante, créditos, disco com leitor, factos e uma barra de acções.

**Architecture:** O cabeçalho continua a ser gerado em Python na construção do site, por funções puras num módulo novo (`biblioteca/capa_musica.py`) chamadas em `main.py`. O `<h1>` continua a ser o primeiro elemento da página (é daí que o MkDocs tira o título) e leva o sobrescrito e o tom gigante em atributos `data-`, desenhados por CSS; o resto da faixa é um bloco HTML de uma linha logo a seguir. O JavaScript (`biblioteca.js`) trata da estrela, do leitor do Spotify pela API de incorporação, do nome do naipe e da barra do topo.

**Tech Stack:** MkDocs 1.6 + Material 9.8, Python 3.13 com pytest, CSS e JavaScript simples (sem bibliotecas novas), Playwright (WebKit e Chromium) e o simulador do Xcode para verificar.

**Spec:** `specs/2026-12-02-cabecalho-da-musica-design.md`. Tela de design: https://claude.ai/artifact/NAjP4DaNR5b4PR4RH5ARZA (quadros «E · Cartaz com o disco», «E · música típica», «E · música com poucos dados», «B · ao deslizar»).

## Global Constraints

- Texto visível, comentários e mensagens de commit em português de Portugal, no estilo do repositório («Assunto: frase curta»). Os commits acabam com `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.
- O site é público: nada de dados pessoais novos.
- O primeiro elemento do Markdown da página continua a ser `# Título { .musica-capa__titulo … }` (o MkDocs 1.6 só tira o título da página do primeiro elemento se for um `h1`).
- Depois da capa há sempre a linha `<div class="musica-capa__fim"></div>`: `biblioteca/pagina_musica.py` e `biblioteca/discografia.py` encontram o fim da capa por ela.
- Nenhuma página mais larga que o ecrã de 320 a 1280 px; alvos de toque com 44 px ou mais; contraste de texto 4,5:1 (texto secundário sobre o vermelho: branco a 92 %).
- Título sem hífenes automáticos e com a palavra mais comprida a caber a 320 px (regra do #220, `clamp(1.8rem, 11.8vw, 3.6rem)` para os títulos normais).
- Cores e letra do site: `--tum-vermelho` #c8102e, `--tum-vermelho-escuro` #a50d26, `--tum-tinta` #16181d, `--tum-linha`, `--tum-fundo-suave`, `--tum-letra`.
- Nada do Spotify é carregado antes do primeiro toque em «ouvir».
- Sem dependências novas. Não fazer push nem merge sem o Daniel pedir.

## Review Focus

1. **Título com uma palavra comprida** («Hermanamiento») a 320 px: não pode ficar com o tamanho grande nem sair da faixa. Teste em `titulo_curto` (Tarefa 1) e na auditoria (Tarefa 7).
2. **Valores da ficha que não são nomes simples** (ligação em Markdown, vírgulas, parênteses, «Tradicional»): os créditos mostram-nos tal como estão e a ligação continua a ser ligação. Teste em `creditos` (Tarefa 1).
3. **Página com um cartão do Spotify escrito à mão** para a mesma faixa (`alborada-minhota`, `sonho`): não podem aparecer dois leitores. Teste em `sem_cartao_da_faixa` (Tarefa 3).
4. **Estreia sem ano, ou actuações todas no mesmo ano:** sem facto ESTREIA; sem «DESDE» repetido. Teste em `factos` (Tarefa 1).
5. **Navegação instantânea:** ao sair de uma música para outra página, a barra do topo deixa de ser vermelha, o tom e a pausa saem dela e a gravação pára. Verificação na Tarefa 7.

---

### Task 1: Dados e marcação da capa

**Files:**
- Create: `biblioteca/capa_musica.py`
- Create: `tests/test_capa_musica.py`
- Modify: `biblioteca/cifras.py` (apagar `capa` e `_PRIMEIRO_H1`), `tests/test_cifras.py:70-79` (apagar o teste de `capa`)

**Interfaces:**
- Produces:

```python
@dataclass
class Gravacao:
    album: str
    ano: int
    faixa: int          # número da faixa no álbum, a contar de 1
    spotify: str        # identificador da faixa

@dataclass
class DadosCapa:
    classificacao: str = ""                 # chave do catálogo: "original", "versao", "arranjo", "terceira-parte", "lab" ou ""
    ficha: dict = field(default_factory=dict)
    tom: str = ""                           # já legível: "B♭m"
    rotulo_tom: str = ""                    # "Tom" ou "Cifra em"
    gravacao: Gravacao | None = None
    anos_em_palco: list[int] = field(default_factory=list)   # um ano por actuação

def legivel(acorde: str) -> str
def tom_da_cifra(cifra_md: str) -> str
def tom(ficha: dict, cifra_md: str | None) -> tuple[str, str]
def titulo_curto(titulo: str) -> bool
def sobrescrito(classificacao: str) -> str
def creditos(ficha: dict) -> str
def factos(dados: DadosCapa) -> list[tuple[str, str]]
def capa(markdown: str, dados: DadosCapa) -> str
```

- [ ] **Step 1: Escrever os testes que falham** em `tests/test_capa_musica.py`

```python
from biblioteca import capa_musica as c


def test_legivel():
    assert c.legivel("Bbm") == "B♭m"
    assert c.legivel("F#m") == "F♯m"
    assert c.legivel("B") == "B"


def test_tom_da_cifra_e_a_fundamental_com_menor():
    assert c.tom_da_cifra("SOLISTA\n\n[E]Linha [A]outra\n") == "E"
    assert c.tom_da_cifra("[Am7/G|x02010]Linha\n") == "Am"
    assert c.tom_da_cifra("[Cmaj7]Linha\n") == "C"
    assert c.tom_da_cifra("[F#m]Linha\n") == "F#m"
    assert c.tom_da_cifra("Sem acordes\n") == ""


def test_tom_do_catalogo_ganha_a_cifra():
    assert c.tom({"tonalidade": "Bbm"}, "[E]x") == ("B♭m", "Tom")
    assert c.tom({}, "[E]x") == ("E", "Cifra em")
    assert c.tom({}, None) == ("", "")


def test_titulo_curto():
    assert c.titulo_curto("Alborada Minhota")           # 16 caracteres, palavras até 9
    assert c.titulo_curto("Ai Coração")
    assert not c.titulo_curto("Adeus é Sempre Adeus")   # 20 caracteres
    assert not c.titulo_curto("Hermanamiento")          # palavra de 13 letras


def test_sobrescrito():
    assert c.sobrescrito("original") == "Original da Tuna"
    assert c.sobrescrito("versao") == "Versão"
    assert c.sobrescrito("terceira-parte") == "Terceira parte"
    assert c.sobrescrito("") == ""                       # «Por classificar» não aparece


def test_creditos_juntam_rotulos_com_o_mesmo_valor():
    assert c.creditos({"musica": "Gago", "letra": "Gago", "arranjo": "Gago"}) == (
        '<p class="musica-capa__creditos">Música, letra e arranjo: Gago</p>')
    assert c.creditos({"musica": "Tradicional", "letra": "Pélvis (estrofes) / Kaga nisso (refrão)"}) == (
        '<p class="musica-capa__creditos">Música: Tradicional · Letra: Pélvis (estrofes) / Kaga nisso (refrão)</p>')
    assert c.creditos({}) == ""


def test_creditos_mantem_ligacoes():
    out = c.creditos({"musica": "[O Meu Amor Mariñeiro, de Fuxan os Ventos](https://exemplo.pt/x)"})
    assert '<a href="https://exemplo.pt/x">O Meu Amor Mariñeiro, de Fuxan os Ventos</a>' in out


def test_factos_ate_tres_pela_ordem():
    d = c.DadosCapa(ficha={"tempo": "160bpm", "estreia": "2012 — I Noites de Ronda"},
                    tom="B♭m", rotulo_tom="Tom", anos_em_palco=[2012, 2013, 2024])
    assert c.factos(d) == [("Tom", "B♭m"), ("Tempo", "160bpm"), ("Estreia", "2012")]
    d = c.DadosCapa(tom="E", rotulo_tom="Cifra em", anos_em_palco=[2003] + [2010] * 32 + [2024])
    assert c.factos(d) == [("Cifra em", "E"), ("Em palco", "34 vezes"), ("Desde", "2003")]
    d = c.DadosCapa(anos_em_palco=[2023, 2024, 2024])
    assert c.factos(d) == [("Em palco", "3 vezes"), ("Desde", "2023"), ("Última vez", "2024")]


def test_factos_casos_pobres():
    assert c.factos(c.DadosCapa()) == []
    assert c.factos(c.DadosCapa(anos_em_palco=[2024])) == [("Em palco", "1 vez"), ("Última vez", "2024")]
    assert c.factos(c.DadosCapa(ficha={"estreia": "numa noite de ronda"})) == []


def test_capa_completa():
    d = c.DadosCapa(classificacao="original", ficha={"musica": "Gago"}, tom="B♭m", rotulo_tom="Tom",
                    gravacao=c.Gravacao("Essência", 2014, 1, "2ZIJDjiJ5BRdV6BF3WfNur"), anos_em_palco=[2012])
    out = c.capa("# Alborada Minhota\n\n## Cifra\n", d)
    linhas = out.split("\n")
    assert linhas[0] == ('# Alborada Minhota { .musica-capa__titulo .musica-capa__titulo--curto '
                         'data-sobre="Original da Tuna" data-tom="B♭m" }')
    assert linhas[2].startswith('<div class="musica-capa__resto">') and linhas[2].endswith("</div>")
    assert '<p class="musica-capa__creditos">Música: Gago</p>' in linhas[2]
    assert ('<div class="musica-capa__disco" data-id="2ZIJDjiJ5BRdV6BF3WfNur" data-album="Essência" data-ano="2014">'
            '<a href="https://open.spotify.com/track/2ZIJDjiJ5BRdV6BF3WfNur">Ouvir no Spotify</a>'
            '<span>Faixa 1 de Essência (2014)</span></div>') in linhas[2]
    assert ('<dl class="musica-capa__factos"><div><dt>Tom</dt><dd>B♭m</dd></div>'
            '<div><dt>Em palco</dt><dd>1 vez</dd></div><div><dt>Última vez</dt><dd>2012</dd></div></dl>') in linhas[2]
    assert linhas[3] == '<div class="musica-capa__fim"></div>'
    assert out.endswith("\n## Cifra\n")


def test_capa_so_com_titulo():
    out = c.capa("# Hermanamiento {#x}\n\ntexto\n", c.DadosCapa())
    assert out.startswith("# Hermanamiento { .musica-capa__titulo }\n\n<div class=\"musica-capa__fim\"></div>\n")
    assert "musica-capa__resto" not in out
    assert c.capa("Sem título\n", c.DadosCapa(tom="E", rotulo_tom="Cifra em")) == "Sem título\n"
```

- [ ] **Step 2: Correr e ver falhar**

Run: `pytest tests/test_capa_musica.py -q`
Expected: FAIL com `ModuleNotFoundError` ou `ImportError` para `capa_musica`.

- [ ] **Step 3: Implementar `biblioteca/capa_musica.py`** com as assinaturas acima.

Decisões que os testes não fixam sozinhos:
- `tom_da_cifra`: primeiro `[…]` que comece por `A`–`G`; devolve a fundamental (com `#`/`b`) e junta `m` se o sufixo começar por `m` e não por `maj`. Não converte para ♭/♯ (isso é de `legivel`, que `tom` aplica).
- `creditos`: campos por esta ordem, `musica` («Música»), `letra` («Letra»), `arranjo` («Arranjo»); campos com o mesmo valor juntam-se («Música, letra e arranjo»: só o primeiro rótulo com maiúscula; vírgulas e « e » antes do último); grupos separados por « · ». O valor passa por `markdown.markdown(...)` de uma linha, sem o `<p>` de fora, como faz `biblioteca/render.py:273-276`.
- `factos`: candidatos por esta ordem — tom (se houver), «Tempo» (`ficha["tempo"]`), «Estreia» (primeiro número de 4 algarismos de `ficha["estreia"]`), «Em palco» («1 vez» / «N vezes»), «Desde» (ano mais antigo; só sem «Estreia» e se for diferente do mais recente), «Última vez» (ano mais recente). Devolve os 3 primeiros.
- `capa`: o título perde os atributos que tivesse (como hoje); `--curto` e os `data-` só entram quando se aplicam; `data-tom` só com tom. O bloco `musica-capa__resto` é uma só linha, sem linhas em branco, e não existe se estiver vazio. Valores escapados com `html.escape`.

- [ ] **Step 4: Apagar `capa` e `_PRIMEIRO_H1` de `biblioteca/cifras.py` e o teste respectivo em `tests/test_cifras.py`** (`main.py` é ligado na Tarefa 3; até lá o `import` em `main.py` não é exercitado pelos testes).

- [ ] **Step 5: Correr os testes**

Run: `pytest tests/test_capa_musica.py tests/test_cifras.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add biblioteca/capa_musica.py tests/test_capa_musica.py biblioteca/cifras.py tests/test_cifras.py
git commit -m "Música: dados e marcação do cabeçalho novo"
```

### Task 2: Anos em palco e barra de acções

**Files:**
- Modify: `biblioteca/festivais_dados.py` (junto a `onde_tocamos`, linha ~446), `biblioteca/pagina_musica.py:13-45`
- Test: `tests/test_festivais_dados.py`, `tests/test_interactiva.py:78`, `tests/test_percussao_tablaturas.py:119-129`

**Interfaces:**
- Produces: `festivais_dados.anos_em_palco(slug: str, festivais: list[Festival]) -> list[int]` (um ano por actuação, pela ordem de `festivais`); `pagina_musica.atalhos(markdown: str) -> str` passa a devolver a barra de acções.

- [ ] **Step 1: Testes que falham**

Em `tests/test_festivais_dados.py`:

```python
def test_anos_em_palco_um_por_actuacao(tmp_path: Path):
    festivais = fd.carregar(_docs(tmp_path))   # «sonho» no Ciclone de 2024 e nos Padrecos de 2023
    assert fd.anos_em_palco("sonho", festivais) == [2024, 2023]
    assert fd.anos_em_palco("adeus", festivais) == [2024]      # item com duas músicas seguidas
    assert fd.anos_em_palco("nada", festivais) == []
```

Em `tests/test_percussao_tablaturas.py`, `test_pagina_de_musica_arrumada`: no `md` de exemplo, a linha das pílulas passa a `<div class="musica-capa__fim"></div>` e a do título fica igual; as três últimas asserções passam a:

```python
    out = pm.com_atalhos(out)
    assert out.index("musica-capa__fim") < out.index('<nav class="musica-accoes"') < out.index("## Cifra")
    assert pm.atalhos("# T\n\n## Cifra\n") == ""  # um só destino não precisa de acções
```

Em `tests/test_interactiva.py`, `test_atalho_para_a_partitura_interactiva` passa a:

```python
    out = pagina_musica.atalhos(pagina)
    assert out.index('href="#cifra"') < out.index('href="#tocar"') and ">Tocar</a>" in out
```

E um teste novo em `tests/test_percussao_tablaturas.py` (com `import re` no topo):

```python
def test_accoes_rotulos_e_numero():
    md = "# T\n\n## Cifra\n\n## Partitura interactiva\n\n## Por instrumento\n\n## Onde a tocámos\n"
    out = pm.atalhos(md)
    assert out.startswith('<nav class="musica-accoes" aria-label="Nesta página" data-n="4">')
    assert [m for m in re.findall(r'<a href="#([a-z-]+)" data-accao="([a-z-]+)">', out)] == [
        ("cifra", "cifra"), ("tocar", "tocar"), ("por-instrumento", "por-instrumento"), ("onde-a-tocamos", "onde-a-tocamos")]
    assert ">Tocar</a>" in out and ">Tocámos</a>" in out and ">Por instrumento</a>" in out
    assert out.count("<svg") == 4 and out.endswith("</nav>\n")
    seis = md + "\n### Partitura {#partitura}\n\n### Áudio {#audio}\n"
    assert 'data-n="6"' in pm.atalhos(seis) and 'data-n="5"' in pm.atalhos(seis.replace("### Áudio {#audio}", ""))
    assert 'data-n="2"' in pm.atalhos("# T\n\n## Cifra\n\n## Onde a tocámos\n")
```

- [ ] **Step 2: Correr e ver falhar**

Run: `pytest tests/test_festivais_dados.py tests/test_interactiva.py tests/test_percussao_tablaturas.py -q`
Expected: FAIL (`anos_em_palco` não existe; `saltos` em vez de `musica-accoes`).

- [ ] **Step 3: Implementar**

- `anos_em_palco`: o mesmo percurso de `onde_tocamos` (festivais → noites → alinhamento → `musicas_de(it)`), a juntar `int(f.ano)` (`Festival.ano` é texto). `onde_tocamos` não muda.
- `atalhos`: cada acção é `<a href="#ancora" data-accao="ancora"><span class="musica-accoes__icone" aria-hidden="true"><svg …></svg></span>Rótulo</a>`. Rótulos: Cifra, **Tocar** (para `#tocar`), Por instrumento, Partitura, Áudio, **Tocámos** (para `#onde-a-tocamos`). Um ícone de traço por âncora (24×24, `stroke="currentColor"`, `fill="none"`, `stroke-width="1.8"`): linhas de texto para a cifra, triângulo de tocar, microfone, nota musical, onda de som, alfinete de mapa. `_FIM_DA_CAPA` e `com_atalhos` não mudam.

- [ ] **Step 4: Correr os testes**

Run: `pytest -q`
Expected: PASS em tudo menos no que dependa de `main.py` (nenhum teste depende).

- [ ] **Step 5: Commit**

```bash
git add biblioteca/festivais_dados.py biblioteca/pagina_musica.py tests/
git commit -m "Música: anos em palco e barra de acções em vez dos atalhos"
```

### Task 3: Ligar em `main.py`

**Files:**
- Modify: `main.py:302-316` (bloco «Página de uma música»), `biblioteca/discografia.py` (função nova junto a `com_leitor`), `biblioteca/render.py:269` (campos que a ficha salta)
- Test: `tests/test_percussao_tablaturas.py`, `tests/test_render.py`

**Interfaces:**
- Consumes: `capa_musica.DadosCapa`, `Gravacao`, `tom`, `capa` (Tarefa 1); `festivais_dados.anos_em_palco` (Tarefa 2); `discografia.gravacoes(albuns, slug) -> list[tuple[Album, Faixa]]` (já existe).
- Produces: `discografia.sem_cartao_da_faixa(markdown: str, spotify_id: str) -> str`.

- [ ] **Step 1: Testes que falham**

```python
def test_sem_cartao_da_faixa_tira_so_o_da_mesma_faixa():
    cartao = '<div class="spotify" data-tipo="track" data-id="AAAAAAAAAAAAAAAAAAAAAA"><a href="https://open.spotify.com/track/AAAAAAAAAAAAAAAAAAAAAA">Ouvir no Spotify</a></div>\n'
    outro = cartao.replace("AAAAAAAAAAAAAAAAAAAAAA", "BBBBBBBBBBBBBBBBBBBBBB")
    md = "# T\n\n" + cartao + "\n" + outro + "\n## Cifra\n"
    out = discografia.sem_cartao_da_faixa(md, "AAAAAAAAAAAAAAAAAAAAAA")
    assert "AAAAAAAAAAAAAAAAAAAAAA" not in out and "BBBBBBBBBBBBBBBBBBBBBB" in out
    assert discografia.sem_cartao_da_faixa(md, "") == md
```

Em `tests/test_render.py`, `test_ficha`: a ligação em Markdown passa a ser testada no campo `estreia` (o `musica` sai da ficha), e junta-se a asserção de que uma música com `musica`, `arranjo` e `estreia` só mostra a linha «Estreia»:

```python
    cat.musicas["essencia"].ficha.update(musica="Alguém", arranjo="Outro", estreia="[2012](https://exemplo.test/x), numa ronda")
    html = render.ficha(cat, "essencia")
    assert '<tr><th>Estreia</th><td><a href="https://exemplo.test/x">2012</a>, numa ronda</td></tr>' in html
    assert "Música" not in html and "Arranjo" not in html
```

- [ ] **Step 2: Correr e ver falhar**

Run: `pytest tests/test_percussao_tablaturas.py tests/test_render.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementar**

- `sem_cartao_da_faixa`: apaga a linha `<div class="spotify" data-tipo="track" data-id="ID"…</div>` dessa faixa (e a linha em branco a seguir).
- `render.py:269`: a ficha salta `("tonalidade", "tempo", "letra", "musica", "arranjo")` e o comentário por cima acompanha. A estreia fica na ficha, por extenso (a capa só mostra o ano).
- `main.py`, no bloco da página de música: ler `docs/musicas/<slug>/cifra.md` se existir; `tom, rotulo = capa_musica.tom(f, texto_da_cifra)`; a gravação é `gravacoes(...)[0]` se houver (a função já devolve do álbum mais recente para o mais antigo), com `faixa = album.faixas.index(faixa) + 1`; `anos_em_palco` de `_FESTIVAIS["lista"]` quando `_FESTIVAIS` existe; chamar `capa_musica.capa(...)`; com gravação, `sem_cartao_da_faixa(...)`; deixar de chamar `_cifras.capa` e `_discografia.com_leitor` nestas páginas (`com_leitor` fica para quem o use noutras).

- [ ] **Step 4: Construir o site e conferir três páginas**

Run:
```bash
mkdocs build -q -d /tmp/site-capa 2>&1 | tail -3
python - <<'EOF'
import re
for s, esperado in (("alborada-minhota", ("Original da Tuna", 'data-tom="B♭m"', "Faixa 1 de Essência (2014)", "<dt>Tom</dt>")),
                    ("adeus-e-sempre-adeus", ("Faixa 11 de Essência (2014)", "<dt>Cifra em</dt><dd>E</dd>", "34 vezes")),
                    ("ai-coracao", ("<dt>Em palco</dt><dd>6 vezes</dd>", "<dt>Desde</dt><dd>2023</dd>"))):
    h = open(f"/tmp/site-capa/musicas/{s}/index.html", encoding="utf-8").read()
    assert re.search(r"<title>[^<]*" + {"alborada-minhota": "Alborada Minhota", "adeus-e-sempre-adeus": "Adeus é Sempre Adeus", "ai-coracao": "Ai Coração"}[s], h), s
    assert h.count('class="spotify"') == 0 and h.count("musica-capa__disco") <= 1, s
    for e in esperado:
        assert e in h, (s, e)
print("ok")
EOF
```
Expected: `ok` (o título da página continua certo; um só leitor; os factos esperados). Os valores são os dos dados de hoje, tirados dos quadros da tela; se algum não bater, confirmar primeiro no catálogo e nos festivais se o dado mudou, antes de mexer no código.

- [ ] **Step 5: `pytest -q`**, depois commit

```bash
git add main.py biblioteca/discografia.py biblioteca/render.py tests/
git commit -m "Música: o cabeçalho novo passa a ser gerado na página"
```

### Task 4: CSS do cabeçalho

**Files:**
- Modify: `docs/_assets/stylesheets/extra.css` — substituir os blocos `.musica-capa__*` (linhas ~2848-2930), `.saltos` (~514-536, mais as menções em ~2958-3048 e na impressão ~485-502) e `.favorita` (~954-990); `overrides/main.html` não muda.

**Interfaces:**
- Consumes: a marcação das Tarefas 1 e 2 (`h1.musica-capa__titulo[data-sobre][data-tom]`, `--curto`, `.musica-capa__resto`, `__creditos`, `__disco`, `__factos`, `.musica-capa__fim`, `nav.musica-accoes[data-n]`, `.musica-accoes__icone`) e o `nav.caminho` que o modelo já põe antes do conteúdo.
- Produces: classes que o JavaScript usa — `.favorita` (botão redondo dentro de `.caminho`), `.musica-capa__disco--a-tocar`, `.capa-topo`, `.capa-topo__tom`, `.capa-topo__tocar`, `.capa-topo__progresso`.

- [ ] **Step 1: Escrever o CSS**, seguindo os quadros da tela (medidas a 390 px; em `rem` com a raiz de 20 px do tema):

- **Faixa:** nas páginas com `.musica-capa__titulo`, `.caminho`, o `h1` e `.musica-capa__resto` (ou `.musica-capa__fim` quando não há resto) são vermelhos e encostam-se sem frestas; o último leva o corte `clip-path: polygon(0 0, 100% 0, 100% calc(100% - 46px), 0 100%)` e 104 px de espaço em baixo. A partir de 45em é um cartão de cantos de 1rem dentro da coluna, como hoje.
- **`.caminho` na faixa:** `display: flex; justify-content: space-between; align-items: center`; a ligação «Músicas» branca a 92 %, 14 px, altura 44 px, com uma seta «←» antes (`::before`, decorativa).
- **Sobrescrito:** `h1::before { content: attr(data-sobre); display: block; }` 11,5 px, peso 600, `letter-spacing: 0.12em`, `text-transform: uppercase`.
- **Título:** normal como hoje; `--curto` com `clamp(2.2rem, 15.4vw, 4.2rem)`, `line-height: 0.9`, `letter-spacing: -0.045em`.
- **Tom gigante:** `h1::after { content: attr(data-tom) / ""; }` com um `@supports not` a cair para `content: attr(data-tom)`; `position: absolute; top: -44px; right: -22px; font-size: 218px; font-weight: 600; letter-spacing: -0.07em; color: transparent; -webkit-text-stroke: 1.5px rgb(255 255 255 / 26%); pointer-events: none; white-space: nowrap`. O `h1` fica `position: relative; overflow-x: clip; overflow-y: visible`. Só com `[data-tom]`.
- **Créditos:** 15 px, branco a 92 %; ligações brancas sublinhadas.
- **Disco:** linha `flex` de 64 px: a capa (64×64, fundo `--tum-tinta`, cantos de 4 px, com `data-album` em cima e `data-ano` em baixo por `::before`/`::after`) e o disco redondo a sair para a direita (`repeating-radial-gradient` em tons de preto, etiqueta branca ao centro), o texto e o botão redondo branco de 56 px com o triângulo vermelho. Sem JavaScript vê-se a ligação «Ouvir no Spotify» (branca, sublinhada, 44 px de altura) e a legenda. `--a-tocar`: a linha passa a ter só o `iframe` do Spotify (80 px, cantos de 12 px).
- **Factos:** `dl` em grelha de 3 colunas iguais com 16 px de intervalo; cada facto com filete em cima (branco a 45 %), `dt` 10,5 px peso 600 `letter-spacing: 0.12em` maiúsculas, `dd` 25 px peso 500.
- **Barra de acções:** cartão branco com cantos de 24 px e sombra `0 14px 36px rgb(22 24 29 / 18%)`, `margin: -74px 16px 0`, grelha de `attr(data-n)` colunas (`[data-n="2"]`…`[data-n="5"]`; `[data-n="6"]` em 3 colunas); cada acção é uma coluna com o círculo de 52 px (`--tum-fundo-suave`; a primeira com `--tum-tinta` e ícone branco) e o rótulo a 13 px. A 320 px, com 5 acções, o círculo desce para 44 px e o rótulo para 11,5 px.
- **Estrela:** `.favorita` é um botão redondo de 44 px com contorno branco a 55 %; `[aria-pressed="true"]` enche a estrela de branco. O texto fica só para leitores de ecrã.
- **Lápis de editar:** escondido nas páginas com `.musica-capa__titulo`.
- **Barra do site:** até 76.234375em, `body:has(.musica-capa__titulo) .md-header` com fundo `--tum-vermelho` e texto branco. `.capa-topo` (tom em pílula com contorno branco a 60 %, botão de pausa de 40 px) só se vê quando `.md-header__title--active`; `.capa-topo__progresso` é uma linha de 3 px por baixo da barra, `transform-origin: 0 50%`. A linha de progresso de leitura que já existe (`body:has(.musica-capa__titulo) .md-header::after`, linha ~3034) fica escondida enquanto a barra tiver `.capa-topo__progresso`, e passa a `--tum-tinta` sobre a barra vermelha para se ver.
- **Escuro (`[data-md-color-scheme="slate"]`):** faixa e barra em `--tum-vermelho-escuro`; cartão das acções em `--tum-fundo-suave` com texto claro.
- **Impressão:** `.musica-accoes`, `.musica-capa__disco`, `.favorita` e os pseudo-elementos do `h1` não se imprimem; título e factos a preto sobre branco.
- **Movimento:** sem animações novas; nada dentro de `prefers-reduced-motion: no-preference` além do que já existe.

- [ ] **Step 2: Construir e medir** com Playwright (WebKit), nas três músicas da Tarefa 3, a 320, 390 e 768 px:

```python
# para cada página e largura:
assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
t = page.evaluate("(() => { const h = document.querySelector('h1.musica-capa__titulo'); return [h.scrollWidth <= h.clientWidth + 1, getComputedStyle(h).hyphens]; })()")
assert t == [True, "manual"]
assert all(w >= 44 and h >= 44 for w, h in page.evaluate("[...document.querySelectorAll('.musica-accoes a, .caminho a')].map(a => { const r = a.getBoundingClientRect(); return [r.width, r.height]; })"))
```
Expected: sem falhas; capturas das três páginas a 390 px comparadas à vista com os quadros da tela.

- [ ] **Step 3: Commit**

```bash
git add docs/_assets/stylesheets/extra.css
git commit -m "Música: desenho do cabeçalho novo (faixa, disco, factos e acções)"
```

### Task 5: Estrela e nome do naipe

**Files:**
- Modify: `docs/_assets/javascripts/biblioteca.js` — `musicaAberta` (~529-560) e uma função nova chamada em `preparar` (~708)

**Interfaces:**
- Consumes: `lerLista`/`gravarLista`, `ESTRELA`, `ler(CHAVE)`/`ler(CHAVE_NOME)` (já existem); `nav.caminho`, `nav.musica-accoes a[data-accao="por-instrumento"]`, os painéis `#guias-<instrumento>`.

- [ ] **Step 1: `musicaAberta`**: o botão `.favorita` passa a ser posto dentro de `nav.caminho` (no fim), com `aria-label` «Marcar como favorita» / «Tirar das favoritas», `aria-pressed`, e o texto num `<span>` só para leitores de ecrã. O armazenamento (`tum-favoritas`, `tum-recentes`) não muda. Continua a não duplicar o botão quando `preparar` corre outra vez.

- [ ] **Step 2: `accaoDoNaipe()`**: se houver instrumento guardado e existir `#guias-<valor>` na página, a acção `por-instrumento` fica com o nome guardado (`CHAVE_NOME`) e `href="#guias-<valor>"`; senão fica como veio. Corre em `preparar`, e outra vez quando a pessoa muda o instrumento na página.

- [ ] **Step 3: Verificar com Playwright** (WebKit, 390 px, `musicas/adeus-e-sempre-adeus/`):

```python
page.click(".caminho .favorita")
assert page.get_attribute(".caminho .favorita", "aria-pressed") == "true"
page.reload(); assert page.get_attribute(".caminho .favorita", "aria-pressed") == "true"
page.evaluate("localStorage.setItem('tum-instrumento','guitarras'); localStorage.setItem('tum-instrumento-nome','Guitarras')")
page.reload()
a = page.locator('.musica-accoes a[data-accao="por-instrumento"]')
assert a.inner_text().strip() == "Guitarras" and a.get_attribute("href") == "#guias-guitarras"
```
Expected: PASS; sem instrumento guardado, o rótulo é «Por instrumento».

- [ ] **Step 4: Commit**

```bash
git add docs/_assets/javascripts/biblioteca.js
git commit -m "Música: estrela na faixa e acção com o nome do naipe"
```

### Task 6: Leitor do disco e barra do topo

**Files:**
- Modify: `docs/_assets/javascripts/biblioteca.js` — função nova `discoDaCapa(el)` junto a `leitorSpotify` (~415), `prepararMedia` (~485) e `preparar` (~708)

**Interfaces:**
- Consumes: `.musica-capa__disco[data-id]` (Tarefa 1); as classes da Tarefa 4; `h1.musica-capa__titulo[data-tom]`.
- Produces: nada para outras tarefas.

- [ ] **Step 1: `discoDaCapa(el)`**: troca a ligação «Ouvir no Spotify» por um botão redondo com `aria-label` «Ouvir a gravação» (mantendo a legenda «Faixa N de …»). Ao primeiro toque: carrega `https://open.spotify.com/embed/iframe-api/v1` (uma vez por sessão; `window.onSpotifyIframeApiReady`), cria o controlador com `uri: "spotify:track:<id>"`, `height: 80`, dentro da linha do disco, junta `--a-tocar` e chama `togglePlay()`. Se a API não carregar em 8 s, cai para o comportamento de hoje (um `iframe` de incorporação com `autoplay=1`).

- [ ] **Step 2: Um leitor de cada vez**: quando a gravação começa (`playback_update` com `isPaused === false`), pausa os `audio`/`video` da página; quando um `audio`/`video` começa (`prepararMedia`), pausa a gravação.

- [ ] **Step 3: Barra do topo** (`capaNoTopo()`, chamada em `preparar`): tira o `.capa-topo` que exista; numa página com `h1.musica-capa__titulo`, põe em `.md-header__inner`, antes do botão do tema, um `div.capa-topo` com `span.capa-topo__tom` (o `data-tom`, se houver) e, depois de a gravação ter sido posta a tocar, `button.capa-topo__tocar` («Pausar» / «Continuar a gravação») e a linha `.capa-topo__progresso`, com `transform: scaleX(posição / duração)` a cada `playback_update`. Ao sair da página (novo `preparar`), o controlador é destruído e a gravação pára.

- [ ] **Step 4: Verificar no simulador do Xcode** (iPhone, site servido em `localhost`): tocar em ouvir → aparece o leitor do Spotify a tocar; deslizar → a barra do topo mostra título, tom e pausa, e a linha avança; pausa na barra pára o som; pôr uma guia a tocar pára a gravação; ir a «Músicas» pelo menu → barra branca, sem tom nem pausa, sem som.

- [ ] **Step 5: Commit**

```bash
git add docs/_assets/javascripts/biblioteca.js
git commit -m "Música: ouvir a gravação no cabeçalho e pausa na barra do topo"
```

### Task 7: Verificação completa e PR

**Files:**
- Modify: `docs/como-contribuir.md` se descrever os atalhos ou a estrela da página da música (uma frase)

- [ ] **Step 1: `pytest -q`** — tudo a passar.
- [ ] **Step 2: Auditoria de todas as páginas** (`mkdocs build`, servidor local): Chromium a 320, 390, 768 e 1280 px e WebKit a 320 e 390 px. Em todas: nenhuma mais larga que o ecrã, nenhum erro de JavaScript. Nas 92 páginas de música: o título não sai da faixa nem tem hífen, acções e estrela com 44 px ou mais, e o `<title>` da página começa pelo nome da música.
- [ ] **Step 3: Review Focus 5** com Playwright: abrir uma música, ir a «Músicas» pelo menu (navegação instantânea) e confirmar que `.capa-topo` saiu e que a barra deixou de ser vermelha.
- [ ] **Step 4: Simulador do Xcode**, iPhone e iPad mini, claro e escuro: Alborada Minhota, Adeus é Sempre Adeus e Ai Coração comparadas com os quadros da tela; estrela, ouvir, pausa no topo, acções com e sem instrumento escolhido; a barra do Safari não fica tingida depois de usar o menu.
- [ ] **Step 5: Impressão**: pré-visualização de impressão de uma música (Playwright, `emulate_media(media="print")`): título e factos a preto, sem acções nem disco.
- [ ] **Step 6: Commit do que faltar e abrir o PR** (`gh pr create`), com capturas de antes e depois na descrição; o merge fica à espera do Daniel.
