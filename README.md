# tum-manual-ensaiador
Repositório para o Manual do Ensaiador

## Build e Deployment
O Manual do Ensaiador está disponibilizado em [manual-ensaiador.tum.pt](manual-ensaiador.tum.pt). Cada <em>push</em> feito para o branch `main` despoletará uma <em>gh-action</em>, que fará build da documentação e a disponibilizará no servidor de produção.
O servidor é um droplet no [Digital Ocean](https://cloud.digitalocean.com/) com uma instalação de **nginx** que serve este site estático em `/var/www/tum-manual-ensaiador`, atrás de uma autentição básica de HTTP.

Mais informações contactar o gestor em admin@arcum.pt.
