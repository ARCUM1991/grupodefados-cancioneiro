"""Leitor local das gravações fornecidas pelo grupo."""
from html import escape

MODELOS = [
    ('periodicidade', 'Periodicidade local', 'Modelo actual · padrões rítmicos em janelas de 4 e 8 segundos.'),
    ('batidas', 'Intervalos entre batidas', 'Batidas detectadas no áudio · andamento calculado pela distância entre elas.'),
    ('plp', 'Pulsação local predominante (PLP)', 'Pulsação reconstruída a partir dos padrões locais e do alinhamento dos ataques.'),
]


def leitor(faixa, raiz=''):
    if not faixa.audio:
        return ''
    src = escape(f'{raiz}/{faixa.audio}', quote=True)
    dados = src.removesuffix('.mp3') + '.json'
    panels = ''.join(
        f'<section class="audio-cd__modelo" data-modelo="{ident}" aria-label="{name}">'
        f'<div class="audio-cd__modelo-topo"><h3>{i}. {name}</h3>'
        '<output class="audio-cd__bpm">A carregar…</output></div>'
        f'<p class="audio-cd__descricao">{description}</p>'
        f'<div class="audio-cd__grafico"><svg role="img" aria-label="Curva de andamento: {name}"></svg></div></section>'
        for i,(ident,name,description) in enumerate(MODELOS,1))
    return (f'<section class="audio-cd" data-analise="{dados}">'
            f'<audio controls preload="none" aria-label="Ouvir {escape(faixa.titulo, quote=True)}" src="{src}"></audio>'
            '<div class="audio-cd__interface" hidden>'
            '<div class="audio-cd__controlos"><button type="button" class="audio-cd__play">Reproduzir</button>'
            '<output class="audio-cd__relogio">0:00</output></div>'
            '<label>Duração<input class="audio-cd__posicao" type="range" min="0" max="100" value="0" step="0.1" aria-label="Posição na gravação"></label>'
            '<p class="audio-cd__escala"></p>' + panels +
            '<p class="audio-cd__estado" role="status">A carregar os três modelos…</p>'
            '<p class="audio-cd__nota">Andamento estimado automaticamente, ainda não revisto. Os três gráficos usam as mesmas escalas. Linha contínua: maior suporte no áudio. Tracejado: estimativa por continuidade, incluindo pausas e extremos. Clica em qualquer gráfico para ouvir esse momento.</p>'
            '</div>'
            f'<a class="audio-cd__download" href="{src}" download>Descarregar MP3 · {escape(faixa.duracao)}</a></section>')
