# Festivais com dados no topo da página

## Porquê

As 211 páginas de festivais (`docs/actuacoes/festivais/<ano>/<festival>.md`) são texto livre, com o mesmo modelo: lista com tuna organizadora, cidade, datas, stream e ensaiador; secção "Espectáculo" com uma subsecção por noite (local, vídeo, alinhamento); "Prémios"; "Notas"; às vezes "Retrospectiva do Ensaiador" e "Fotografia e multimédia".

Como são texto, nada se liga: não há palmarés, não se filtra por cidade ou prémio, as músicas do alinhamento não ligam às páginas das músicas, e os erros não se vêem (120 páginas com `#TODO`, 9 com datas de outro ano, a mesma música escrita de várias formas).

## Abordagem escolhida (B)

Os dados passam para o bloco `---` no topo de cada página. O texto que é de pessoas (notas, retrospectivas, fotografias) fica no corpo, como está. A ficha, as noites, os vídeos, os alinhamentos e os prémios passam a ser desenhados a partir dos dados, por isso não ficam repetidos no corpo.

Alternativas consideradas: (A) catálogo de festivais em YAML à parte, como as músicas — mais arrumado, mas obriga a editar dois ficheiros e a reescrever tudo; (C) só arrumar o texto — não dá palmarés, filtros nem ligações.

## Formato

```yaml
---
festival:
  nome: XXIV Tágides - Festival Internacional de Tunas Universitárias
  curto: XXIV Tágides
  datas: [2016-03-11, 2016-03-12]       # ou só o ano, se não se souber
  cidade: Almada
  organizadora: anTUNiA - Tuna de Ciências e Tecnologia da Universidade Nova de Lisboa
  organizadora_url: https://www.facebook.com/anTUNiA
  ensaiador: [Bitoques]
  stream: [{titulo: Dia 12, url: https://www.youtube.com/watch?v=cGaAGRk5rKo}]
  premios: [Melhor Estandarte, Melhor Instrumental, Tuna Mais Tuna]
  noites:
    - nome: Noite de Festival (Sábado)
      data: 2016-03-12
      local: Academia Almadense
      video: r_d0EGAcj8g
      alinhamento:
        - {musica: odessa-bulgarish, t: 0}     # slug da música, se tiver página
        - {musica: festa-dos-vencidos, t: 216}
        - {titulo: Partizan + I Will Survive}  # sem página: só o título
---
```

- `musica` é o slug do catálogo; o título e a ligação vêm de lá. `titulo` é para o que não tem página (medleys, músicas antigas).
- `t` é o segundo do vídeo da noite (ou um `url` próprio, quando o vídeo é outro).
- Prémios numa lista fechada (`catalogo/premios.yaml`), com os nomes acertados: as 46 grafias actuais reduzem-se a cerca de 30. "Participação Extra-Concurso" e "Nenhum Prémio Arrecadado" passam a `concurso: extra` / `premios: []`.
- Campos que não se sabem não se escrevem (acaba o `#TODO`).

## O que o site passa a ter

1. **Ficha igual em todos os festivais**: datas, cidade, organizadora, ensaiador, prémios, e cada noite com o vídeo e o alinhamento (cada música liga à sua página e ao minuto do vídeo).
2. **Palmarés** (`actuacoes/festivais/premios/`): prémios por ano e contagem por prémio (Melhor Tuna, Melhor Solista…).
3. **Todos os festivais numa tabela** no índice, com filtro (como o das músicas): ano, nome, cidade, prémios.
4. **"Onde a tocámos"** em cada página de música: festivais, noite e ligação ao vídeo nesse minuto.
5. **Avisos no build** (não param o build): festival sem datas ou com datas fora do ano da pasta, música do alinhamento desconhecida, prémio fora da lista.

## Migração

Um script lê as 211 páginas (o modelo é regular), escreve o bloco de dados e tira do corpo o que passou para os dados. O resto do corpo fica igual. Músicas do alinhamento ligam-se por nome (com uma tabela de aliases: "O Fim" → `fim`, "Fonte e o teu Nome" → `a-fonte-e-o-teu-nome`…). O que não se reconhecer fica como `titulo` e aparece nos avisos.

As 9 datas de outro ano não se adivinham: ficam só com o ano da pasta e aparecem nos avisos para alguém corrigir.

## Fora deste trabalho

- Festivais de 2025 e 2026 (precisam de fonte).
- Preencher os ensaiadores em falta (precisa de quem saiba).
- `actuacoes/fitu/` e `particulares.md`: ficam como estão.
