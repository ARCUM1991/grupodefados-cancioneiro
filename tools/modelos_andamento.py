"""Dois estimadores independentes para comparar com a periodicidade local.

Só partilham a curva de ataques e a grelha visual. Não usam os BPM do modelo
actual. PLP: Fourier local com fase + overlap-add de sinusóides (Grosche/Müller).
Batidas: programação dinâmica sobre ataques, com prior global flexível (Ellis).
"""
import bisect
import math
import statistics

FPS = 50
TEMPOS = range(50, 181)


def grelha(duration):
    times = [i/4 for i in range(int(duration*4)+1)]
    if times[-1] < duration:
        times.append(duration)
    return times


def curva_intervalos(beats, strengths, duration):
    """BPM entre batidas, mediana de 3 intervalos, interpolação monotónica.

    Batidas com suporte fraco e intervalos fora de 40–220 BPM são indicados
    como estimativa. Não são eliminados só para as curvas concordarem.
    """
    from tools.analisar_andamento import interpolar
    if len(beats) < 2:
        return []
    times = [(a+b)/2 for a,b in zip(beats,beats[1:])]
    raw = [60/(b-a) for a,b in zip(beats,beats[1:])]
    values = [statistics.median(raw[max(0,i-1):min(len(raw),i+2)]) for i in range(len(raw))]
    confidence = [min(a,b) for a,b in zip(strengths,strengths[1:])]
    queries = grelha(duration)
    values_dense = interpolar(times,values,queries)
    result = []
    for t,bpm in zip(queries,values_dense):
        i = min(len(times)-1,max(0,bisect.bisect_right(times,t)-1))
        if i+1<len(times) and abs(times[i+1]-t)<abs(times[i]-t): i+=1
        valid = times[0]<=t<=times[-1] and confidence[i]>=.2 and 40<=raw[i]<=220
        result.append({'time':t,'bpm':round(bpm,2),
                       'confidence':round(confidence[i],3) if times[0]<=t<=times[-1] else 0,
                       'estimated':not valid})
    return result


def tempo_global(rows):
    """Prior global obtido directamente da evidência de periodicidade."""
    if not rows:
        return 100
    votes = [sum(max(0,row[k]) for _,row in rows) for k in range(len(TEMPOS))]
    return list(TEMPOS)[max(range(len(votes)), key=votes.__getitem__)]


def batidas_dinamicas(onsets, reference):
    """Selecciona batidas no sinal de ataques; não amostra uma curva de BPM."""
    if not onsets or max(onsets)<=0:
        return [], []
    signal = [sum(onsets[max(0,i-1):i+2])/len(onsets[max(0,i-1):i+2]) for i in range(len(onsets))]
    scale = math.sqrt(sum(v*v for v in signal)/len(signal)) or 1
    signal = [v/scale for v in signal]
    period = 60*FPS/reference
    minimum, maximum = max(1,int(period*.5)), int(period*2)
    penalties = {lag: 4*math.log(lag/period)**2 for lag in range(minimum,maximum+1)}
    scores = [0.0]*len(signal); parents = [-1]*len(signal)
    for i, strength in enumerate(signal):
        best, prev = 0, -1
        for lag in range(minimum,min(maximum,i)+1):
            value = scores[i-lag]-penalties[lag]
            if value>best: best,prev=value,i-lag
        scores[i]=strength+best
        parents[i]=prev
    # Termina numa batida suportada, não no silêncio final.
    candidates = [i for i,v in enumerate(signal) if v>=.2]
    if not candidates: return [], []
    end = max(candidates, key=scores.__getitem__)
    indices=[]
    while end>=0:
        indices.append(end); end=parents[end]
    indices.reverse()
    return [i/FPS for i in indices], [min(1,signal[i]/2) for i in indices]


def pulsacao_local(onsets, window=4, hop=.5):
    """Fourier tempogram -> sinusóides de fase óptima -> overlap-add -> picos.

    Não usa o caminho de autocorrelação nem as batidas do outro modelo.
    """
    if not onsets or max(onsets)<=0: return [], []
    half=int(window*FPS/2)
    offsets=list(range(-half,half+1))
    hann=[.5+.5*math.cos(math.pi*i/half) for i in offsets]
    kernels=[([math.cos(2*math.pi*bpm/60*i/FPS) for i in offsets],
              [math.sin(2*math.pi*bpm/60*i/FPS) for i in offsets]) for bpm in TEMPOS]
    pulse=[0.0]*len(onsets); weights=[0.0]*len(onsets)
    for center in range(0,len(onsets),int(hop*FPS)):
        signal=[onsets[center+i] if 0<=center+i<len(onsets) else 0 for i in offsets]
        mean=sum(signal)/len(signal)
        weighted=[(v-mean)*w for v,w in zip(signal,hann)]
        norm=sum(abs(v) for v in weighted)
        if norm<1e-10: continue
        best=(-1,0,0,0)
        for k,(cosines,sines) in enumerate(kernels):
            real=sum(a*b for a,b in zip(weighted,cosines))
            imag=sum(a*b for a,b in zip(weighted,sines))
            magnitude=math.hypot(real,imag)
            if magnitude>best[0]: best=(magnitude,k,real,imag)
        magnitude,k,real,imag=best
        if magnitude<1e-10: continue
        cosines,sines=kernels[k]
        reliability=min(1,magnitude/norm)
        for j,offset in enumerate(offsets):
            i=center+offset
            if 0<=i<len(pulse):
                pulse[i]+=hann[j]*(real*cosines[j]+imag*sines[j])/magnitude*reliability
                weights[i]+=hann[j]
    pulse=[max(0,p/w) if w else 0 for p,w in zip(pulse,weights)]
    candidates=[i for i in range(1,len(pulse)-1) if pulse[i]>pulse[i-1] and pulse[i]>=pulse[i+1] and pulse[i]>.015]
    # Suprimir apenas picos mais próximos que 0,27 s, abaixo da gama analisada.
    accepted=[]
    for i in sorted(candidates,key=lambda i:pulse[i],reverse=True):
        pos=bisect.bisect_left(accepted,i)
        if (pos and i-accepted[pos-1]<.27*FPS) or (pos<len(accepted) and accepted[pos]-i<.27*FPS): continue
        accepted.insert(pos,i)
    return [i/FPS for i in accepted], [min(1,pulse[i]/.3) for i in accepted]


def modelos(onsets, rows, baseline, duration):
    reference=tempo_global(rows)
    beat_times,beat_strengths=batidas_dinamicas(onsets,reference)
    plp_times,plp_strengths=pulsacao_local(onsets)
    return [
        {'id':'periodicidade','name':'Periodicidade local','description':'Modelo actual · padrões rítmicos em janelas de 4 e 8 segundos.', 'points':baseline},
        {'id':'batidas','name':'Intervalos entre batidas','description':'Batidas detectadas no áudio · BPM pela distância entre batidas, com mediana de três intervalos.',
         'referenceBpm':reference,'beats':beat_times,'points':curva_intervalos(beat_times,beat_strengths,duration)},
        {'id':'plp','name':'Pulsação local predominante (PLP)','description':'Sinusóides locais alinhadas com os ataques · pulsação reconstruída e BPM entre os seus picos.',
         'beats':plp_times,'points':curva_intervalos(plp_times,plp_strengths,duration)}]
