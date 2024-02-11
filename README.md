# tum-manual-ensaiador
Repositório para o Manual do Ensaiador

## Build e Deployment
O Manual do Ensaiador está disponibilizado em [manual-ensaiador.tum.pt](manual-ensaiador.tum.pt). Cada <em>push</em> feito para o branch `main` despoletará uma <em>gh-action</em>, que fará build da documentação e a disponibilizará no servidor de produção.
O servidor é um droplet no [Digital Ocean](https://cloud.digitalocean.com/) com uma instalação de **nginx** que serve este site estático em `/var/www/tum-manual-ensaiador`, atrás de uma autentição básica de HTTP.

Mais informações contactar o gestor em admin@arcum.pt.

## Local development

**Setup do projecto**

1. Criar um virtual environment para o projecto: `python3 -m venv .venv`.
2. Activar o virtual environment: `source .venv/bin/activate`.
3. Instalar as dependências do projecto: `pip install -r requirements.txt`
4. Instalar os pre-commit hooks do repositório: `pre-commit install`

**Desenvolvimento**

Servir o site: `mkdocs serve`.
