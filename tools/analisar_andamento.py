"""Análise offline do CD, sem dependências além de ffmpeg/ffprobe.

python tools/analisar_andamento.py [ficheiro.mp3 ...]
As estimativas não substituem a revisão musical. A continuidade reduz erros
metade/dobro, mas não determina por si só a unidade de pulsação correcta.
"""
import array
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

# Permite execução directa e importação nos testes.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

BPMS = list(range(50, 181))
FPS = 50


def caminho_continuo(rows, step=1):
    """Viterbi: evidência local + custo de mudança proporcional ao intervalo.

    Sem impor um BPM constante: rampas e mudanças sustentadas continuam possíveis.
    """
    if not rows:
        return []
    # Só transições até 15% por segundo: não mudar a unidade da pulsação
    # subitamente. As janelas sem evidência não votam no andamento.
    vizinhos = [[(j, 2*abs(math.log2(b/a)) + 18*math.log2(b/a)**2/step)
                 for j, a in enumerate(BPMS) if abs(math.log2(b/a)) <= .2*step]
                for b in BPMS]
    costs = [-v for v in rows[0]]
    back = []
    for row in rows[1:]:
        next_costs, parents = [], []
        for k, options in enumerate(vizinhos):
            value, parent = min((costs[j]+penalty, j) for j, penalty in options)
            next_costs.append(value-row[k])
            parents.append(parent)
        costs = next_costs
        back.append(parents)
    k = min(range(len(costs)), key=costs.__getitem__)
    path = [BPMS[k]]
    for parents in reversed(back):
        k = parents[k]
        path.append(BPMS[k])
    return list(reversed(path))


def envelope(path):
    bands = []
    for low, high in [(80, 300), (300, 1500), (1500, 3500)]:
        raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-af',
            f'highpass=f={low},lowpass=f={high}', '-ac','1','-ar','8000','-f','s16le','-'])
        samples = array.array('h', raw)
        if sys.byteorder != 'little':
            samples.byteswap()
        energy = [math.log1p(math.sqrt(sum(v*v for v in samples[j:j+160])/160))
                  for j in range(0,len(samples)-160,160)]
        flux = [max(0, b-a) for a,b in zip(energy,energy[1:])]
        scale = statistics.mean(flux) or 1
        bands.append([min(v/scale, 10) for v in flux])
    return [sum(v)/len(v) for v in zip(*bands)]


def evidencias(onsets, window=8, step=1):
    rows = []
    half = int(window*FPS/2)
    for center in range(half, len(onsets)-half, int(step*FPS)):
        t = center/FPS
        a = onsets[center-half:center+half]
        mean = statistics.mean(a)
        a = [v-mean for v in a]
        correlations = {}
        for lag in range(15, 122):
            num = sum(a[k]*a[k-lag] for k in range(lag,len(a)))
            den = math.sqrt(sum(v*v for v in a[lag:])*sum(v*v for v in a[:-lag]))
            correlations[lag] = num/den if den else 0
        def at(lag):
            lo = int(lag)
            f = lag-lo
            return correlations.get(lo,0)*(1-f)+correlations.get(lo+1,0)*f
        scores = [.8*at(3000/bpm)+.2*at(6000/bpm)-.15*max(0,at(1500/bpm)) for bpm in BPMS]
        rows.append((t,scores))
    return rows


def analisar(path):
    duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration',
                       '-of','default=noprint_wrappers=1:nokey=1',str(path)]))
    onsets = envelope(path)
    short = evidencias(onsets, window=4, step=.5)
    long = dict(evidencias(onsets, window=8, step=.5))
    # Contexto longo estabiliza a pulsação; a janela curta segue o rubato.
    context_rows = [(t,r) for t,r in sorted(long.items()) if t.is_integer()] or short
    context_path = caminho_continuo([r if max(r)>=.1 else [0]*len(BPMS) for _,r in context_rows], step=1)
    anchor = dict(zip([t for t,_ in short],interpolar([t for t,_ in context_rows],context_path,[t for t,_ in short])))
    rows = []
    for t,r in short:
        ref = anchor.get(t,context_path[0] if t<context_rows[0][0] else context_path[-1])
        combined = [.7*a+.3*b for a,b in zip(r,long.get(t,r))]
        # Banda da pulsação de contexto: não converter uma oitava gradual
        # numa falsa grande desaceleração. Ainda permite rubato local de ±35%.
        combined = [v if abs(math.log2(bpm/ref))<=.44 else -10 for bpm,v in zip(BPMS,combined)]
        rows.append((t,combined))
    result = curva_continua(rows, duration, step=.5)
    from tools.modelos_andamento import modelos
    comparison = modelos(onsets, sorted(long.items()), result, duration)
    return {'version':4,'models':comparison,'duration':duration,'windowSeconds':[4,8],'stepSeconds':.25,
            'method':'Ataques em três bandas; janelas de 4 e 8 segundos a cada 0,5 s; trajecto com continuidade; interpolação cúbica monotónica. Trechos incertos e extremos são estimativas prolongadas, não medições. Não revisto.',
            'points':result}


def interpolar(x, y, queries):
    """Hermite monotónico: curva suave sem criar máximos ou mínimos novos."""
    if len(x)==1:
        return [y[0]]*len(queries)
    slopes=[(b-a)/(v-u) for u,v,a,b in zip(x,x[1:],y,y[1:])]
    tangents=[slopes[0]]
    for a,b in zip(slopes,slopes[1:]):
        tangents.append(2*a*b/(a+b) if a*b>0 else 0)
    tangents.append(slopes[-1])
    out=[]; i=0
    for t in queries:
        if t<=x[0]: out.append(y[0]); continue
        if t>=x[-1]: out.append(y[-1]); continue
        while i<len(x)-2 and t>x[i+1]: i+=1
        h=x[i+1]-x[i]; u=(t-x[i])/h
        out.append((2*u**3-3*u*u+1)*y[i]+(u**3-2*u*u+u)*h*tangents[i]
                   +(-2*u**3+3*u*u)*y[i+1]+(u**3-u*u)*h*tangents[i+1])
    return out


def curva_continua(rows, duration, step=.5):
    if not rows or max(max(r) for _,r in rows)<.08:
        return []  # silêncio: não inventar uma pulsação
    scores=[r if max(r)>=.08 else [0]*len(BPMS) for _,r in rows]
    trajectory=caminho_continuo(scores,step)
    values=[]; confidence=[]
    for (_,r), bpm in zip(rows,trajectory):
        k=bpm-50
        # Refinamento sub-BPM só nos máximos locais, sem mudar de pulsação.
        offset=0
        if 0<k<len(BPMS)-1 and r[k]>max(r[k-1],r[k+1]):
            offset=max(-.5,min(.5,.5*(r[k-1]-r[k+1])/(r[k-1]-2*r[k]+r[k+1])))
        values.append(bpm+offset)
        confidence.append(max(0,r[k]))
    smooth=[sum(values[j]*w for j,w in [(max(0,i-1),.2),(i,.6),(min(len(values)-1,i+1),.2)]) for i in range(len(values))]
    times=[t for t,_ in rows]
    queries=[i/4 for i in range(int(duration*4)+1)]
    if queries[-1]<duration: queries.append(duration)
    bpms=interpolar(times,smooth,queries)
    result=[]
    for t,bpm in zip(queries,bpms):
        i=min(len(rows)-1,max(0,round((t-times[0])/step)))
        supported=times[0]<=t<=times[-1] and confidence[i]>=.08 and confidence[i]>=max(rows[i][1])*.3
        result.append({'time':min(duration,round(t,3)),'bpm':round(bpm,2),
                       'confidence':round(confidence[i],3) if times[0]<=t<=times[-1] else 0,
                       'estimated':not supported})
    return result


if __name__ == '__main__':
    paths = [Path(p) for p in sys.argv[1:]] or sorted((Path(__file__).resolve().parents[1]/'docs/material/audio/serenata-1992').glob('*.mp3'))
    for path in paths:
        data = analisar(path)
        path.with_suffix('.json').write_text(json.dumps(data,ensure_ascii=False))
        valid = [p['bpm'] for p in data['points'] if p['bpm'] is not None]
        print(path.stem, f'{len(valid)}/{len(data["points"])} pontos', f'{min(valid)}–{max(valid)} BPM' if valid else 'sem pulsação', flush=True)
