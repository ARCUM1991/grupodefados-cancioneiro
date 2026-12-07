import math
from tools.analisar_andamento import BPMS, caminho_continuo, evidencias


def row(tempo):
    return [math.exp(-((b-tempo)/2)**2) for b in BPMS]


def test_nao_salta_entre_pulsacao_e_dobro():
    rows=[]
    for i in range(60):
        rows.append([max(v*(1 if i%2 else .8),w*(.8 if i%2 else 1))
                     for v,w in zip(row(75),row(150))])
    path=caminho_continuo(rows)
    assert max(path)-min(path)<5


def test_preserva_aceleracao_e_abrandamento():
    target=list(range(80,111))+list(range(109,79,-1))
    path=caminho_continuo([row(v) for v in target])
    assert max(abs(a-b) for a,b in zip(path,target))<=2
    assert path[30]-path[0]>=25
    assert path[30]-path[-1]>=25


def test_mudanca_sustentada_nao_e_achatada():
    target=[80]*20+[100]*30
    path=caminho_continuo([row(v) for v in target])
    assert abs(path[0]-80)<=2
    assert abs(path[-1]-100)<=2


def test_silencio_nao_inventa_pulsacao():
    assert all(max(scores)==0 for _,scores in evidencias([0]*600))


def test_pulsos_regulares_120_bpm():
    onset=[1 if i%25==0 else 0 for i in range(1000)]
    rows=[s for _,s in evidencias(onset)]
    path=caminho_continuo(rows)
    assert all(abs(v-120)<=1 for v in path)


def test_curva_cobre_duracao_e_identifica_extremos_e_incerteza():
    from tools.analisar_andamento import curva_continua
    rows=[(2+i*.5,row(90+i*.2) if i not in range(8,15) else [0]*len(BPMS)) for i in range(40)]
    curve=curva_continua(rows,25.13)
    assert curve[0]['time']==0 and curve[-1]['time']==25.13
    assert all(p['bpm'] is not None for p in curve)
    assert curve[0]['estimated'] and curve[-1]['estimated']
    assert all(p['estimated'] for p in curve if 6.25<=p['time']<=8.75)
    assert any(not p['estimated'] for p in curve)


def test_curva_silencio_nao_inventa_bpm():
    from tools.analisar_andamento import curva_continua
    assert curva_continua([(i,[0]*len(BPMS)) for i in range(10)],10)==[]


def test_interpolacao_suave_nao_inventa_ondas():
    from tools.analisar_andamento import interpolar
    x=[0,1,2,3,4]; y=[80,90,100,85,80]
    query=[i/100 for i in range(401)]
    values=interpolar(x,y,query)
    assert min(values)>=80 and max(values)<=100
    assert all(a<=b for a,b in zip(values[:200],values[1:201]))
    assert all(a>=b for a,b in zip(values[200:],values[201:]))
    assert all(abs(v-90)<1e-10 for v in interpolar(x,[90]*5,query))
