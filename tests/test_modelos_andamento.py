import math
import statistics
from tools.modelos_andamento import batidas_dinamicas, pulsacao_local, curva_intervalos, modelos


def pulses(times, duration):
    signal=[0.] * int(duration*50)
    for t in times:
        i=round(t*50)
        if i<len(signal): signal[i]=1
    return signal


def test_modelos_silencio_nao_inventam_batidas():
    assert batidas_dinamicas([0]*500,120)==([],[])
    assert pulsacao_local([0]*500)==([],[])
    assert curva_intervalos([],[],10)==[]


def test_batidas_e_plp_detectam_pulsacao_regular():
    signal=pulses([i*.5 for i in range(60)],30)
    for beats,strengths in [batidas_dinamicas(signal,120),pulsacao_local(signal)]:
        assert len(beats)>40
        intervals=[b-a for a,b in zip(beats,beats[1:]) if 3<a<25]
        assert abs(statistics.median(intervals)-.5)<.025
        assert all(a<b for a,b in zip(beats,beats[1:]))
        curve=curva_intervalos(beats,strengths,30)
        assert curve[0]['time']==0 and curve[-1]['time']==30
        assert curve[0]['estimated'] and curve[-1]['estimated']
        assert abs(statistics.median(p['bpm'] for p in curve)-120)<2


def test_modelos_seguem_aceleracao_em_audio_sintetico():
    times=[]; t=0
    while t<30:
        times.append(t)
        t+=60/(90+2*t)
    signal=pulses(times,30)
    for beats,strengths in [batidas_dinamicas(signal,120),pulsacao_local(signal)]:
        curve=curva_intervalos(beats,strengths,30)
        beginning=statistics.median(p['bpm'] for p in curve if 3<p['time']<8)
        end=statistics.median(p['bpm'] for p in curve if 22<p['time']<27)
        assert end-beginning>20


def test_comparacao_nao_copia_curva_de_referencia():
    signal=pulses([i*.5 for i in range(40)],20)
    fake=[{'time':0,'bpm':55,'estimated':True,'confidence':0}]
    result=modelos(signal,[],fake,20)
    assert [m['id'] for m in result]==['periodicidade','batidas','plp']
    assert result[0]['points']==fake
    assert all(statistics.median(p['bpm'] for p in m['points'])>100 for m in result[1:])
    assert result[1]['beats']!=result[2]['beats']
