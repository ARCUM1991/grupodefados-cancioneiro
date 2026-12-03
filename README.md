# tum-manual-ensaiador
Repositório para o Manual do Ensaiador

## Local development

### Setup do projecto

1. Criar um virtual environment para o projecto: `python3 -m venv .venv`.
2. Activar o virtual environment: `source .venv/bin/activate`.
3. Instalar as dependências do projecto: `pip install -r requirements.txt`
   (os cartões de pré-visualização precisam também da biblioteca cairo: `brew install cairo` no macOS, `sudo apt install libcairo2` no Linux)
4. Instalar os pre-commit hooks do repositório: `pre-commit install`

### Desenvolvimento

Servir o site: `mkdocs serve`. Fica em <http://127.0.0.1:8000/>, na raiz, como no domínio público (vem do `site_url` no `mkdocs.yml`).

Correr os testes: `pip install -r requirements-dev.txt && pytest`.

### Biblioteca de material

As partituras, guias, áudios e vídeos vivem num Azure Blob Storage público; o
repositório guarda só o catálogo (`catalogo/`), que diz que ficheiros cada
música tem. O pacote `biblioteca/` lê o catálogo, gera as páginas (macros em
`main.py`) e traz a linha de comandos `python -m biblioteca`
(`validar`, `inventario`, `ingerir`, `verificar`, `enviar`). O uso está descrito
em [Como contribuir](docs/como-contribuir.md).

- O endereço do armazenamento aparece só em `catalogo/config.yaml`.
- Criar o armazenamento: `az login` e depois
  `tools/azure/aprovisionar.sh <subscrição> <grupo> <conta> <região>`.
- Ver o site com ficheiros de uma pasta local, sem Azure: ingerir com
  `BIBLIOTECA_ARMAZENAMENTO_LOCAL=.biblioteca-local`, servir essa pasta por HTTP
  e construir com `BIBLIOTECA_BASE_URL` a apontar para ela.
- Partitura interactiva (`musicas/<música>/partitura/`): liga-se com
  `partitura_interactiva:` no catálogo da música; a página é gerada por
  `hooks/partituras_interactivas.py` e o leitor é o
  [alphaTab](https://alphatab.net/), copiado para
  `docs/_assets/vendor/alphatab-<versão>/` (ver o `LEIA-ME.md` dessa pasta para
  actualizar).
- Desenho e plano: `specs/`.

### Plugins e versões

As versões estão fixadas em `requirements.txt`, para o site não mudar sozinho a
cada deploy. Para actualizar: subir as versões, `pip install -r requirements.txt`,
`mkdocs build --strict` e rever o site.

Plugins em uso, além do `search` e do `macros`:

- **`privacy`** (Material): aloja no próprio site as fontes e os scripts
  externos, em vez de os carregar de servidores de terceiros. Descarrega-os no
  build (precisa de rede) e guarda-os em `.cache/`. O material no Azure fica de
  fora (`assets_exclude`).
- **`glightbox`**: abre as imagens em ecrã inteiro, com zoom.
- **`git-revision-date-localized`**: data de última actualização em cada página;
  por isso a CI faz checkout com o histórico completo (`fetch-depth: 0`).

**Fim de vida do Material for MkDocs (5 de Maio de 2027).** O sucessor é o
[Zensical](https://zensical.org/), da mesma equipa, que lê o mesmo `mkdocs.yml`.
Em Novembro de 2026 (Zensical 0.1.1) o manual já constrói com `zensical build`,
incluindo as macros da biblioteca, o leitor de PDF e as cifras; muda o aspecto
do tema e os plugins acima ainda não foram testados lá. Migrar quando o Zensical
estiver estável e antes do fim de vida do Material.

## Build e Deployment
O Manual do Ensaiador está publicado no GitHub Pages em [manual-ensaiador.tum.pt](https://manual-ensaiador.tum.pt/). O endereço antigo, [arcum1991.github.io/tum-manual-ensaiador](https://arcum1991.github.io/tum-manual-ensaiador/), redirecciona para lá. Cada <em>push</em> para o branch `main` corre o workflow `.github/workflows/pages.yml`, que executa os testes, valida o catálogo, faz `mkdocs build --strict` e publica o resultado.

### Domínio

O domínio é configurado em dois sítios:

- **DNS do `tum.pt`**: um registo `CNAME` de `manual-ensaiador` para `arcum1991.github.io.` (sem registos `A` para o mesmo nome).
- **GitHub**: em *Settings → Pages → Custom domain* do repositório, `manual-ensaiador.tum.pt`, com *Enforce HTTPS* ligado. O deploy é feito pelo workflow, por isso não há ficheiro `CNAME` no repositório.

O workflow lê o endereço configurado no GitHub Pages (`actions/configure-pages`) e passa-o ao MkDocs como `SITE_URL`; se o domínio mudar, basta voltar a correr o deploy. O contentor do Azure já aceita pedidos (CORS) vindos de `https://manual-ensaiador.tum.pt` (ver `tools/azure/aprovisionar.sh`).

### Antigo servidor (descontinuado)
O site era servido por um droplet no [Digital Ocean](https://cloud.digitalocean.com/) com **nginx** e autenticação via `oauth2-proxy`. O droplet já não existe; as configurações ficam abaixo apenas como referência.

<details>
<summary>Docker</summary>

```bash
docker run -d -it --network="host" \
  -v /root/oauth2-proxy:/etc/oauth2-proxy/ \
  bitnami/oauth2-proxy:latest \
  --config /etc/oauth2-proxy/oauth2-proxy.cfg
```

</details>

<details>
<summary>nginx (/etc/nginx/sites-enabled/manual-ensaiador.tum.pt)</summary>

```nginx
# Server block for serving static files on localhost
# This is intended to be used as the target for oauth2-proxy's authenticated requests
server {
    listen 127.0.0.1:8080; # Listen only on localhost
    server_name localhost;

    root /var/www/tum-manual-ensaiador/site;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name manual-ensaiador.tum.pt;
    return 301 https://$host$request_uri;
}

# Main server block for handling HTTPS and proxying to oauth2-proxy
server {
    listen 443 ssl http2;
    server_name manual-ensaiador.tum.pt;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/manual-ensaiador.tum.pt/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/manual-ensaiador.tum.pt/privkey.pem;

    # Proxy all requests to oauth2-proxy
    location / {
        proxy_pass http://127.0.0.1:4180;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Uri $request_uri;
        proxy_set_header X-Auth-Request-Redirect $request_uri;
    }
}
```

</details>

<details>
<summary>oauth2-proxy para Google (/root/oauth2-proxy/oauth2-proxy.config)</summary>

```bash
# Email domains to allow authentication for
provider = "google"
client_id = "{{GOOGLE CLIENT ID}}"
client_secret = "{{GITHUB CLIENT SECRET}}"
authenticated_emails_file = "/etc/oauth2-proxy/allowed_emails.txt"

# Cookie settings
cookie_secret = "{{COOKIE SECRET}}"
cookie_secure = true
cookie_domains = ".manual-ensaiador.tum.pt"

# Callback URL
redirect_url = "https://manual-ensaiador.tum.pt/oauth2/callback"

# Listen on all interfaces
http_address = "0.0.0.0:4180"

# Reverse Proxy
reverse_proxy = true
upstreams = ["http://127.0.0.1:8080"]
```

</details>

<details>
<summary>oauth2-proxy para Github (/root/oauth2-proxy/oauth2-proxy.config)</summary>

```bash
# Email domains to allow authentication for
email_domains = ["*"]

# OAuth2 Provider
provider = "github"

# OAuth2 Client ID and Secret from GitHub
client_id = "{{GITHUB CLIENT ID}}"
client_secret = "{{GITHUB CLIENT SECRET}}"

# Cookie settings
cookie_secret = "{{ COOKIE SECRET }}"
cookie_secure = true
cookie_domains = ".manual-ensaiador.tum.pt"

# GitHub Org to restrict authentication to (optional)
github_org = "ARCUM1991"

# Callback URL
redirect_url = "https://manual-ensaiador.tum.pt/oauth2/callback"

# Listen on all interfaces
http_address = "0.0.0.0:4180"

# Reverse Proxy
reverse_proxy = true

upstreams = ["http://127.0.0.1:8080"]
```

</details>
<hr/>

Mais informações contactar o gestor em admin@arcum.pt.
