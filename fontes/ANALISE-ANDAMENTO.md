# Curva de andamento — CD Serenata

## Interpretação musical

A liberdade rítmica da frase e as suspensões de notas são descritas na literatura sobre a interpretação coimbrã. A pulsação do acompanhamento e a liberdade da voz não têm necessariamente a mesma evolução. Não se pode inferir cada rubato vocal apenas do ritmo agregado de uma gravação.

Fontes consultadas em 7 de dezembro de 2026:

- [«Não sei se canto se rezo»: ambivalências culturais e religiosas do fado (1926–1945)](https://www.academia.edu/121700661/_N%C3%A3o_sei_se_canto_se_rezo_ambival%C3%AAncias_culturais_e_religiosas_do_fado_1926_1945_): descrição da liberdade rítmica e das suspensões na frase coimbrã.
- [Grosche e Müller — Predominant Local Pulse, documentação FMP](https://www.audiolabs-erlangen.de/resources/MIR/FMP/C6/C6S3_PredominantLocalPulse.html): periodicidade local e contexto para seguir mudanças expressivas.
- [Local Periodicity-Based Beat Tracking for Expressive Classical Piano Music (2023)](https://arxiv.org/abs/2308.10355): motivação para seguimento flexível de tempo. O estudo é sobre piano, não valida resultados em fado.

## Modelo implementado (versão 3)

- Ataques positivos da energia logarítmica em três bandas do áudio misturado.
- Autocorrelação com janelas de 4 e 8 segundos, actualizadas a cada meio segundo. Combinação de 70% da evidência curta e 30% da longa.
- A trajectória curta fica numa banda de cerca de ±35% da pulsação de contexto longo, para reduzir mudanças graduais de oitava. Isto pode limitar mudanças reais muito extremas e exige revisão.
- Selecção global de uma trajectória de 50–180 BPM, com custo de transição para reduzir mudanças de unidade da pulsação; penalização de sub-harmónicos. Não é uma implementação do PLP citado.
- Refinamento sub-BPM nos máximos locais e suavização curta (0,2 / 0,6 / 0,2).
- Interpolação cúbica monotónica a cada 0,25 segundos: não cria oscilações nem extremos fora dos pontos de controlo. Esta densidade visual não equivale à precisão da análise.
- A trajectória é mostrada durante toda a faixa. Onde o suporte é fraco, continua tracejada. Antes/depois das janelas válidas prolonga-se o valor extremo e marca-se como estimativa. Silêncio integral não recebe BPM inventados.

A curva representa a tendência estimada do conjunto. Não são batidas anotadas por um músico, nem uma medição isolada da voz. Não há validação musical dos valores absolutos, da unidade da pulsação ou de cada aceleração. O indicador de confiança é força de periodicidade, não uma probabilidade calibrada. Pausas e suspensões exigem especial cuidado; a linha prolongada nessas regiões não afirma que exista uma pulsação audível.

Regenerar: `.venv/bin/python tools/analisar_andamento.py`. Os testes incluem ambiguidades de metade/dobro, rampas, mudança sustentada, silêncio, cobertura temporal e interpolação sem oscilações artificiais.

## Comparação de três modelos (versão 4)

As 12 músicas do CD têm três gráficos empilhados, com as mesmas escalas temporal e de BPM, o mesmo cursor e um único leitor. Cada gráfico apresenta o seu próprio BPM e tendência. Clicar em qualquer um desloca o áudio e todos os cursores. A escala é a união das gamas dos três modelos; não se normalizam os resultados para concordarem.

1. **Periodicidade local:** preserva a análise v3 descrita acima.
2. **Intervalos entre batidas:** programação dinâmica sobre o sinal de ataques a 50 Hz. Um prior global, obtido directamente da evidência de autocorrelação, penaliza intervalos muito afastados da pulsação de referência. Os BPM resultam dos intervalos entre batidas seleccionadas, com mediana de três intervalos. O prior pode dificultar mudanças de tempo extremas; batidas em posições pouco suportadas ficam assinaladas como estimativas. É uma implementação própria de programação dinâmica, não um modelo neuronal.
3. **PLP:** tempograma de Fourier (50–180 BPM), janelas Hann de 4 s a cada 0,5 s; selecciona a sinusóide dominante com fase alinhada em cada janela; soma por overlap-add e rectifica a parte positiva. Os BPM são calculados pelos intervalos entre picos da pulsação reconstruída. Não usa o caminho de BPM do modelo 1 nem as batidas do modelo 2. Pode escolher outro nível de pulsação ou falhar em passagens sem periodicidade.

Os três modelos partilham a extracção de ataques multibanda e a interpolação visual, mas usam estimadores diferentes. Os dados guardam os instantes das batidas dos modelos 2 e 3, além das curvas. Nenhuma divergência é escondida por correcção manual ou por cópia da curva actual. Não foi feita separação de voz/acompanhamento nesta comparação.

A implementação PLP segue o método descrito na [documentação FMP de Grosche/Müller](https://www.audiolabs-erlangen.de/resources/MIR/FMP/C6/C6S3_PredominantLocalPulse.html), com a grelha e a normalização acima especificadas. Os testes usam pulsos regulares, aceleração sintetizada e silêncio, além de verificarem cobertura e presença dos três modelos em todas as faixas. Não substituem avaliação humana das gravações.

Nota de validação de ligações: a página do Academia.edu acima foi consultada durante a pesquisa, mas devolve HTTP 403 ao verificador automático. Só esse endereço está excluído do markdown-link-check.
