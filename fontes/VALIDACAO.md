# Verificação da montagem

- Catálogo: 40 músicas; 18 com partitura interactiva.
- Fontes: 59 entradas de «Cancioneiro e Guias», 46 gravações de «Áudios de Ensaios» e 17 recursos de guitarra portuguesa; todas referenciadas.
- Material local: 78 documentos (incluindo os PDFs separados por música).
- `pytest -q`: 212 testes aprovados.
- `python -m biblioteca validar`: catálogo válido.
- `mkdocs build --strict`: construção concluída.
- Todas as ligações locais, imagens, scripts, PDFs e ficheiros das partituras no site construído foram verificadas: nenhum destino em falta.
- Os 26 ficheiros Guitar Pro locais foram abertos pelo parser alphaTab sem erros e com pistas válidas.
- Browser: pesquisa «cancao» encontra as três músicas; PDF individual abre no leitor; Canção das Lágrimas desenha a partitura e apresenta os controlos; guia de À Meia-noite ao Luar carrega no leitor Drive com duração de 3:45; vista móvel revista a 390 px, e modos claro/escuro revistos.

A reprodução sonora integral de cada gravação não foi auditada. Os leitores da Drive dependem da rede e das permissões originais; cada um tem uma ligação directa alternativa. Não foi feita publicação no domínio nem alteração de DNS.
