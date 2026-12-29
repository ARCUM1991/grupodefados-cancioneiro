# Cancioneiro do Grupo de Fados da ARCUM

[Repositório](https://github.com/ARCUM1991/grupodefados-cancioneiro) · [Pipeline de publicação](https://github.com/ARCUM1991/grupodefados-cancioneiro/actions/workflows/pages.yml)

Cancioneiro adaptado do [Manual do Ensaiador da TUM](https://github.com/ARCUM1991/tum-manual-ensaiador/), a partir do commit `7b954fd2b0c457f799fd9bb199a2738255b8066f`.

## Estrutura visual

Mantém a capa animada, a tipografia, a grelha de cartões, os atalhos e os leitores do projecto de referência. A capa usa fotografias das actuações do Grupo de Fados, com a identidade em carvão, dourado e azul escuro.

## Conteúdo

- 54 músicas, organizadas por presença no CD: 12 no CD e 42 fora do CD.
- Letras e acordes com transposição nas músicas com cifra disponível; originais e guias preservados.
- 18 músicas com partitura interactiva alphaTab.
- 12 gravações do CD com leitor local e três curvas de andamento empilhadas: periodicidade local, intervalos entre batidas e PLP.
- Actuações, fotografias, discografia e guias por instrumento.
- Pesquisa sem acentos, favoritos, modo claro/escuro e vista móvel.

Os PDFs, ficheiros Guitar Pro, áudios do CD e análises estão em `docs/material/`. Outros guias mantêm as ligações à Drive. Os métodos de análise e as limitações estão em [fontes/ANALISE-ANDAMENTO.md](fontes/ANALISE-ANDAMENTO.md).

## Abrir localmente

```sh
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
mkdocs serve
```

Abrir <http://127.0.0.1:8000/>. Para testar saltos no áudio, executar `mkdocs build --strict` e `python tools/servir_site.py 8000` (servidor com suporte HTTP Range). O site estático pronto a servir é gerado em `site/`:

```sh
python -m biblioteca validar
pytest -q
mkdocs build --strict
```

## Actualizar os conteúdos

- `catalogo/musicas/*.yaml`: músicas, créditos, ficheiros e fontes.
- `catalogo/alinhamentos.yaml` guarda os repertórios por actuação, independentemente da importação dos álbuns. Usa o mesmo identificador com data da página em `docs/actuacoes/`, `slug` para músicas do catálogo e `opcional: true` quando aplicável.
- `catalogo/config.yaml`: raiz do material local e correspondência dos leitores da Drive.
- `catalogo/colecoes.yaml`: cancioneiros, ensaios, exercícios, técnica e pistas.
- `docs/musicas/`: páginas individuais.
- `fontes/*-inventario.json`: inventário completo das três pastas musicais consultadas.
- `fontes/paginas-cancioneiro.json`: correspondência de cada entrada com a página do PDF principal.
- `fontes/importacao.json`: cobertura da importação e notas editoriais.
- `fontes/originais/`: documentos PDF/Guitar Pro de origem, identificados pelo ID da Drive.

A importação é um retrato das fontes; não faz sincronização automática nem altera a Drive. Os ficheiros sem título identificável permanecem nas colecções de origem. O documento Overleaf é uma ligação de referência, sem expor eventuais ligações de edição contidas nele.

## Notas editoriais

A segunda entrada «Fado Hilário» tem créditos diferentes no PDF e mantém uma página própria com aviso. «Vejam Bem» preserva as duas versões em tons diferentes. Os créditos seguem os documentos fornecidos; não foram inventadas letras nem completados dados musicais por suposição.

## Publicação

A pipeline em [.github/workflows/pages.yml](.github/workflows/pages.yml) testa e constrói nos PRs; publica em GitHub Pages quando `main` passa todas as verificações. Suporta domínio próprio e o subcaminho `github.io`, usando a configuração real do Pages.

Ver [PUBLICACAO.md](PUBLICACAO.md) para a primeira publicação, domínio, validação e recuperação de uma versão anterior. O remoto `upstream` aponta apenas para o projecto de referência; o repositório do Grupo de Fados deve ser configurado como `origin`.

## Validação

Depois de compilar o site, executa os testes de interface que também correm no GitHub Pages.

```sh
python -m pip install -r requirements-ux.txt
python -m playwright install --only-shell chromium
python tools/validar_ux.py
```

Se compilaste com um subcaminho, passa o mesmo endereço com `--site-url "$SITE_URL"`. Para usar o Chrome instalado, acrescenta `--canal chrome`. O teste serve `site/` numa porta local temporária e verifica o concerto, os pacotes ZIP, a pesquisa, os filtros, a cópia da proposta de correcção, os índices, o contraste e os leitores.

Abre a [ficha de ensaio](tools/ensaio-ux.html) localmente no navegador para registar a sessão com cinco membros. A ficha calcula resultados sem os enviar ou guardar. Confirma em telemóveis reais o modo de voo, o bloqueio do ecrã, o leitor de ecrã e a rotação. O ensaiador deve rever os tons estimados antes de os registar no catálogo.

Os testes do motor original continuam incluídos. As verificações que dependiam exclusivamente dos dados e festivais da TUM foram substituídas por verificações da importação do Grupo de Fados; os testes genéricos de renderização e leitores mantêm-se. `tests/test_fados.py` verifica a cobertura de todas as fontes, a existência dos documentos e a preservação das variantes.
