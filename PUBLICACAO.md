# Publicar no GitHub Pages

O workflow está em `.github/workflows/pages.yml`. Usa Python 3.13 e as dependências declaradas nos dois ficheiros `requirements*.txt`.

## Primeira publicação

1. Criar ou escolher o repositório próprio do Grupo de Fados. O remoto `upstream` deste checkout é apenas a origem do código da TUM.
2. Adicionar esse repositório como `origin` e enviar o projecto para `main`, incluindo `docs/material/`, as fotografias e os JSON de análise. Não é necessário enviar `site/` ou `.venv/`.
3. No repositório, abrir **Settings → Pages → Build and deployment → Source → GitHub Actions**. Esta configuração deve estar activa antes da execução de publicação; se o primeiro push ocorreu antes, executar o workflow manualmente depois.
4. Executar **Actions → Validar e publicar GitHub Pages → Run workflow**, em `main`, ou enviar uma alteração para `main`.
5. Consultar o endereço no ambiente `github-pages`/passo de publicação. Sem domínio personalizado, o site usa o endereço e subcaminho `github.io` fornecidos pelo Pages.

O workflow não cria o repositório, não altera DNS e não activa o Pages automaticamente. O repositório precisa de permitir GitHub Actions e de suportar Pages no plano/visibilidade escolhidos. Não é necessário criar um token pessoal: a publicação usa o token efémero e OIDC do GitHub Actions.

## Domínio próprio

O domínio pretendido é `cancioneiro.grupodefados.arcum.pt`.

Configurar esse domínio em **Settings → Pages → Custom domain** e o respectivo registo DNS para o domínio Pages da organização que alberga o repositório. Quando a verificação DNS terminar, activar **Enforce HTTPS**.

O workflow lê `base_url` de `actions/configure-pages`; assim o build adapta-se ao domínio próprio ou ao subcaminho `github.io`. Nos PRs pode definir-se a variável de repositório `SITE_URL` para usar um endereço específico na validação. Essa variável não altera o DNS nem substitui a configuração do Pages para a publicação.

Não há `CNAME` fixo no artefacto: o domínio é configurado no Pages. Isto permite testar primeiro em `github.io` sem apontar para um domínio ainda por configurar.

## O que a pipeline faz

- Em PRs: instala dependências, valida o catálogo, executa os testes e verifica o JavaScript; constrói com `mkdocs build --strict` e inspecciona o artefacto. Não publica.
- Em `main`: faz as mesmas verificações, carrega apenas `site/` e publica o artefacto validado.
- O deploy tem permissões `pages: write` e `id-token: write`; o build tem leitura. Uma falha no build impede a publicação. O repositório original `ARCUM1991/tum-manual-ensaiador` está explicitamente excluído do deploy desta adaptação.
- Os MP3 e JSON com os três modelos são servidos como ficheiros estáticos. O build não depende de acesso à Drive, ffmpeg ou reanálise das gravações.
- `tools/verificar_publicacao.py` verifica o tamanho do site (limite de 1 GB), a presença das gravações, os endereços com o prefixo de publicação e os três modelos completos em todas as faixas do CD.

## Reproduzir a validação local

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m biblioteca validar
.venv/bin/python -m pytest -q
node --check docs/_assets/javascripts/audio-cd.js
SITE_URL=https://exemplo.github.io/grupo-de-fados/ .venv/bin/python -m mkdocs build --strict --site-dir /tmp/fados-pages-site
.venv/bin/python tools/verificar_publicacao.py --site-dir /tmp/fados-pages-site --site-url https://exemplo.github.io/grupo-de-fados/
```

Para testar áudio e procura de posições localmente: construir em `site/` e executar `.venv/bin/python tools/servir_site.py 8000`. Este servidor suporta HTTP Range.

## Voltar a uma versão anterior

Reverter o commit problemático através de um PR para `main`. Depois de passar os testes, o workflow publica novamente o site. O repositório conserva o histórico; não é necessário editar a branch `gh-pages`.

Referência: [workflows personalizados do GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
