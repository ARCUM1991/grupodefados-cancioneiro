# Biblioteca de material — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** O manual mostra, por música, todo o material (PDF, áudio, letra, cifra) a partir de um catálogo no repo, com os ficheiros num Azure Blob Storage público e ingestão música a música.

**Architecture:** Um pacote Python `biblioteca/` na raiz lê e valida `catalogo/*.yaml`, gera o HTML das páginas através das macros do MkDocs (`main.py`), e oferece uma CLI (`python -m biblioteca`) para validar, inventariar a Drive, ingerir e verificar. O armazenamento é abstraído (`Local` para testes e desenvolvimento, `Azure` via `az`), e todos os endereços de ficheiros saem de uma única função.

**Tech Stack:** Python 3.12, PyYAML, pytest, MkDocs Material + mkdocs-macros, PDF.js (alojado no site), Azure CLI.

**Spec:** `specs/2026-11-15-biblioteca-de-material-design.md`

## Global Constraints

- O endereço base do armazenamento aparece só em `catalogo/config.yaml` (substituível pela variável de ambiente `BIBLIOTECA_BASE_URL`); nada no catálogo guarda endereços completos.
- `mkdocs build --strict` nunca acede à rede.
- Caminhos de blob: minúsculas, sem acentos nem espaços, `[a-z0-9-]` por segmento mais extensão.
- Blobs imutáveis: a ingestão recusa sobrepor.
- `tipo` ∈ `partitura | guia | audio | tablatura | outro`; `estado` ∈ `repertorio | arquivo | labs | por-classificar`.
- Texto visível ao utilizador em português europeu (ortografia do site: "actuação").
- Credenciais nunca no repo.
- A Drive é só lida.

## Review Focus

1. Catálogo com instrumento fora do vocabulário, ou `guia` sem instrumento → `validar` devolve erro com o ficheiro e o campo; o build falha com mensagem legível. (Task 1)
2. Dois ficheiros da Drive que normalizam para o mesmo nome de blob → a proposta de ingestão desambigua com sufixo `-2`, nunca perde um. (Task 6)
3. Página de música sem entrada no catálogo, ou macro numa página fora de `musicas/` → mensagem de aviso na página, não excepção obscura. (Task 2)
4. Ficheiro com extensão desconhecida (`.mscz`, `.gp5`) → aparece só com link de descarregar. (Task 2)
5. Nomes da Drive com acentos, maiúsculas e artigo ("O Sonho" / "Sonho", "Geres Tónico" / "Gerês Tónico") → o inventário junta-os numa só música. (Task 7)

---

## File Structure

```
biblioteca/__init__.py
biblioteca/nomes.py          slugificar, nome de blob
biblioteca/catalogo.py       modelos, carregar, validar
biblioteca/urls.py           url_ficheiro
biblioteca/render.py         HTML das macros
biblioteca/armazenamento.py  Local, Azure
biblioteca/drive.py          listar e descarregar pastas públicas
biblioteca/ingestao.py       propor e aplicar
biblioteca/inventario.py     Drive → entradas mínimas
biblioteca/__main__.py       CLI
catalogo/config.yaml
catalogo/instrumentos.yaml
catalogo/colecoes.yaml
catalogo/musicas/<slug>.yaml
docs/_assets/vendor/pdfjs/   pdf.min.mjs, pdf.worker.min.mjs
docs/_assets/javascripts/leitor.js
tools/azure/aprovisionar.sh
tests/
requirements-dev.txt
```

---

### Task 1: Catálogo — modelos, carregamento, validação

**Files:** Create `biblioteca/__init__.py`, `biblioteca/nomes.py`, `biblioteca/catalogo.py`, `catalogo/config.yaml`, `catalogo/instrumentos.yaml`, `catalogo/colecoes.yaml`, `requirements-dev.txt`, `tests/test_nomes.py`, `tests/test_catalogo.py`.

**Interfaces — Produces:**
- `nomes.slugificar(texto: str) -> str` — "Dó Menor Entunado" → `do-menor-entunado`.
- `catalogo.Ficheiro(tipo, titulo, caminho, instrumento=None, voz=None, origem=None)`
- `catalogo.Musica(slug, titulo, estado, nomes_alternativos, ficha: dict, ficheiros: list[Ficheiro], drive: list[str], pagina: str)`; `pagina` por omissão `musicas/<slug>/index.md`.
- `catalogo.Catalogo(config: dict, instrumentos: dict[str, str], musicas: dict[str, Musica], colecoes: dict[str, Colecao])`; `Colecao(slug, titulo, ficheiros)`.
- `catalogo.carregar(raiz: Path = Path("catalogo")) -> Catalogo` — lança `ErroCatalogo` com o caminho do ficheiro se o YAML for inválido.
- `catalogo.validar(cat: Catalogo) -> list[str]` — erros legíveis; vazio = válido.
- `catalogo.guardar_musica(raiz: Path, musica: Musica) -> Path` — YAML estável (chaves por ordem fixa, `allow_unicode`).

- [ ] Testes: `slugificar` (acentos, maiúsculas, pontuação, espaços múltiplos); `carregar` de um catálogo em `tmp_path`; `validar` devolve erro para cada um de: estado inválido, tipo inválido, instrumento desconhecido, `guia` sem instrumento, `voz` fora de `baixo|medio-baixo|medio-alto|alto`, caminho com maiúsculas/acentos/espaços/`..`/barra inicial, slug ≠ nome do ficheiro, caminho duplicado entre músicas; `guardar_musica` seguido de `carregar` devolve o mesmo.
- [ ] Correr e ver falhar; implementar; ver passar.
- [ ] `catalogo/instrumentos.yaml` com as 19 pastas de `GUIAS`: acordeao, bandolim, braguesa, cavaquinho, clarinete, contra-baixo, estandartes, euphonium, flauta, guitarras, pandeiretas, percussao, trombone, trompete, violino, vozes, mais `saxofone` e `cajon` (aparecem em Partituras/Essência e em Material Teórico). `Amor a Portugal`, `Hino do Braga`, `Instrumental` em `GUIAS` são músicas/colecções, não instrumentos.
- [ ] `catalogo/config.yaml`: `base_url: https://tummanual.blob.core.windows.net/material` (provisório até o armazenamento existir).

### Task 2: Renderização e macros

**Files:** Create `biblioteca/urls.py`, `biblioteca/render.py`, `tests/test_render.py`. Modify `main.py`, `docs/_assets/stylesheets/extra.css`.

**Interfaces — Consumes:** Task 1. **Produces:**
- `urls.url_ficheiro(config: dict, caminho: str) -> str` — usa `BIBLIOTECA_BASE_URL` se definida.
- `render.ficha(cat, slug) -> str`, `render.material(cat, slug) -> str`, `render.indice_musicas(cat) -> str`, `render.por_instrumento(cat) -> str`, `render.estado_biblioteca(cat) -> str`, `render.colecao(cat, slug) -> str`.
- Macros com o mesmo nome em `main.py`; `ficha()` e `material()` sem argumento tiram o slug do caminho da página (`musicas/<slug>/...` ou `labs/musicas/<slug>/...`).
- Marcação dos leitores: PDF → `<div class="leitor-pdf" data-src="URL" data-titulo="…"></div>` dentro de `<details>`; áudio → `<audio controls preload="none" src="URL">`; sempre um link "Descarregar". Extensão desconhecida → só link.

- [ ] Testes: `material` agrupa guias por instrumento pela ordem de `instrumentos.yaml`; PDF gera `leitor-pdf`, MP3 gera `<audio>`, `.mscz` só link; música sem ficheiros mostra "Ainda sem material no manual" e a lista `drive`; slug inexistente devolve admonition de aviso; `url_ficheiro` respeita a variável de ambiente e escapa o caminho; todo o texto vindo do catálogo é escapado em HTML.
- [ ] Implementar; `main.py` carrega o catálogo uma vez, chama `validar` e lança erro com a lista se não estiver vazio.

### Task 3: Leitor de PDF

**Files:** Create `docs/_assets/vendor/pdfjs/{pdf.min.mjs,pdf.worker.min.mjs,LICENSE}`, `docs/_assets/javascripts/leitor.js`. Modify `mkdocs.yml` (`extra_javascript` com `type: module`), `extra.css`.

- [ ] Obter `pdfjs-dist` 4.x do npm (`npm pack pdfjs-dist@4`), copiar `build/pdf.min.mjs`, `build/pdf.worker.min.mjs` e a licença.
- [ ] `leitor.js`: em cada navegação (`document$.subscribe`), para cada `.leitor-pdf` ainda não iniciado, carrega o PDF **só quando o `<details>` abre**; mostra uma página de cada vez num `<canvas>` à largura do contentor, com anterior/seguinte, "n / total", zoom ±, ecrã inteiro e descarregar; re-renderiza ao redimensionar; em erro mostra "Não foi possível abrir o ficheiro" com o link de descarregar.
- [ ] Verificar no browser (Task 9).

### Task 4: Armazenamento e aprovisionamento

**Files:** Create `biblioteca/armazenamento.py`, `tools/azure/aprovisionar.sh`, `tools/azure/cors.json`, `tests/test_armazenamento.py`.

**Interfaces — Produces:**
- `armazenamento.Local(raiz: Path)` e `armazenamento.Azure(conta: str, contentor: str)`, ambos com `existe(caminho) -> bool`, `carregar(origem: Path, caminho: str) -> None` (lança `JaExiste`), `listar() -> list[str]`.
- `armazenamento.de_config(config: dict) -> Local | Azure` — `config["armazenamento"]` = `{tipo: azure, conta, contentor}` ou `{tipo: local, raiz}`.
- `Azure` chama `az storage blob {exists,upload,list} --auth-mode login`; `upload` com `--overwrite false`, `--content-type` pela extensão e `--content-cache-control "public, max-age=31536000, immutable"`.

- [ ] Testes: `Local` (carregar, existe, recusa sobrepor, listar recursivo); `Azure` com `subprocess.run` substituído, a verificar os argumentos e a tradução de erros.
- [ ] `aprovisionar.sh <subscricao> <grupo> <conta> <regiao>`: cria grupo, conta (`Standard_LRS`, `StorageV2`, `--allow-blob-public-access true`, TLS 1.2), contentor `material` com `--public-access blob`, aplica CORS (origens passadas por `ORIGENS`, por omissão `https://manual-ensaiador.tum.pt https://arcum1991.github.io http://localhost:8000 http://127.0.0.1:8000`; métodos `GET HEAD OPTIONS`; cabeçalhos expostos `Accept-Ranges Content-Range Content-Length`), atribui `Storage Blob Data Contributor` ao utilizador com sessão, e imprime o `base_url`. Idempotente.

### Task 5: Drive

**Files:** Create `biblioteca/drive.py`, `tests/test_drive.py`, `tests/fixtures/drive_pasta.html`.

**Interfaces — Produces:**
- `drive.Entrada(nome, id, tipo: "pasta"|"ficheiro"|"gdoc", url, resourcekey=None)`
- `drive.listar(url_ou_id: str) -> list[Entrada]` — via `https://drive.google.com/embeddedfolderview?id=…[&resourcekey=…]`.
- `drive.percorrer(url, profundidade: int) -> dict` — árvore `{nome: Entrada | dict}`.
- `drive.descarregar(entrada: Entrada, destino: Path) -> Path` — `https://drive.google.com/uc?export=download&id=…`; trata a página de confirmação de ficheiros grandes; falha com erro claro se vier HTML em vez do ficheiro. Google Docs nativos (`gdoc`) exportam como PDF.

- [ ] Testes sobre o HTML guardado em fixture: nomes, ids, tipo, `resourcekey` extraído do link.

### Task 6: Ingestão

**Files:** Create `biblioteca/ingestao.py`, `biblioteca/__main__.py`, `tests/test_ingestao.py`. Modify `docs/como-contribuir.md`.

**Interfaces — Produces:**
- `ingestao.Proposta(origem: Path, origem_drive: str | None, tipo, instrumento, voz, titulo, caminho)`
- `ingestao.propor(slug, ficheiros: list[tuple[Path, str]], cat) -> list[Proposta]` — o segundo elemento é o caminho de origem na Drive (ex. `GUIAS/Bandolim/Essência/x.pdf`), de onde se deduz instrumento e tipo: sob `GUIAS/<instrumento>` → `guia`; sob `Partituras` ou `Pautas` → `partitura`, excepto nomes de parte (`Trompete 1`, `Sax Tenor`) → `guia` do instrumento; `Tablaturas` → `tablatura`; `.mp3/.m4a/.wav/.ogg` fora de `GUIAS` → `audio`. Colisões de caminho resolvem-se com sufixo `-2`, `-3`.
- `ingestao.aplicar(propostas, slug, cat, armazem, raiz_catalogo, raiz_docs) -> Musica` — carrega, acrescenta ao YAML (sem duplicar caminhos), remove de `drive` as pastas ingeridas, cria `index.md` do modelo se faltar.
- CLI: `python -m biblioteca validar`; `… ingerir <slug> [--de-drive URL --como PREFIXO]... [--local PASTA --como PREFIXO]... [--sim]` (mostra a tabela da proposta e só aplica com `--sim` ou confirmação interactiva); `… verificar` (catálogo ↔ armazenamento, nos dois sentidos); `… inventario <url-raiz>`.

- [ ] Testes: regras de `propor` com os nomes reais da Essência; colisão de nomes; `aplicar` contra `Local` em `tmp_path` escreve YAML válido, recusa sobrepor, é idempotente na segunda corrida, cria a página do modelo.
- [ ] Secção "Ingerir uma música" e modelo de página em `como-contribuir.md`.

### Task 7: Inventário

**Files:** Create `biblioteca/inventario.py`, `tests/test_inventario.py`.

**Interfaces — Produces:**
- `inventario.chave(nome: str) -> str` — chave de comparação: slug sem artigo inicial (`o`, `a`, `os`, `as`).
- `inventario.construir(arvore: dict, existentes: dict[str, Musica]) -> list[Musica]` — junta `GUIAS/<instr>/<música>`, `Partituras/<música>`, `Pautas/<música>` pela chave; preserva entradas existentes (só acrescenta `drive` e `nomes_alternativos`); ignora `Tablaturas`, `Outros`, `[IMPRIMIR]`, `Missa`.
- Um mapa de equivalências manuais `catalogo/equivalencias.yaml` (`"do-menor": do-menor-entunado`) aplicado antes de juntar.

- [ ] Testes com uma árvore pequena: junção por acentos/artigo; equivalência manual; não toca em `ficheiros` existentes.
- [ ] Correr contra a Drive real e escrever `catalogo/musicas/*.yaml`.

### Task 8: Páginas

**Files:** Modify `docs/musicas/*/index.md` (12), `docs/musicas/index.md`, `docs/instrumentos/index.md`, `docs/labs/musicas/index.md`, `mkdocs.yml` (nav). Create `docs/musicas/estado.md`, `docs/cancioneiros/index.md`.

- [ ] Cada página de música: título, `{{ ficha() }}`, `{{ material() }}`, depois o texto existente intacto. Campos de ficha que estavam em lista no texto (autores, tonalidade, tempo, estreia) passam para o YAML e saem do texto.
- [ ] Índice, por-instrumento, estado e cancioneiros gerados pelas macros.
- [ ] Sonho: `guia-vozes.md` deixa de usar `cdn_music_dir`; os 5 áudios entram no catálogo como guias de `vozes`. Remover `cdn_music_dir` de `_data.yaml`.

### Task 9: Piloto, CI e verificação final

**Files:** Modify `.github/workflows/pages.yml`, `README.md`.

- [ ] CI: antes do build, `pip install -r requirements-dev.txt`, `pytest`, `python -m biblioteca validar`.
- [ ] Piloto ponta-a-ponta com armazenamento `Local`: ingerir Essência (Partituras + GUIAS) e Sonho a partir da Drive para uma pasta local, servir essa pasta por HTTP com CORS, `BIBLIOTECA_BASE_URL` a apontar para ela, e verificar no browser em largura de telemóvel: PDF abre, pagina, faz zoom; áudio toca; descarregar funciona.
- [ ] `mkdocs build --strict` limpo.
- [ ] Quando houver Azure: `aprovisionar.sh`, actualizar `config.yaml`, repetir a ingestão do piloto com `tipo: azure`, `python -m biblioteca verificar`.
