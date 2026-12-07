"""Importa os PDFs fornecidos pelo grupo, respeitando colunas e posições dos acordes.
Requer pymupdf==1.28.2. Só reescreve cifras que conservam a marca de importação.
"""
from pathlib import Path
import json,re,collections
import pymupdf
ROOT=Path(__file__).resolve().parents[1]
MARK='<!-- Importada do PDF do Grupo de Fados; remover esta marca para preservar edições manuais. -->'
CHORD=re.compile(r'^\(?[A-G][#b]?(?:m|maj|dim|aug|sus|add)?\d*(?:[#b]\d+)?(?:/[A-G][#b]?)?[°º]?\)?$')

def normalize(t):return t.replace('♯','#').replace('♭','b').replace('º','°')

def extract(page):
    chars=[]
    for b in page.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                if s['size']<6 or s['font'].startswith('SFSI') or s['font']=='musix20':continue
                for c in s['chars']:
                    x,y=c['origin']
                    if y<108 or y>705:continue
                    chars.append(dict(t=c['c'],x=x,y=y,end=c['bbox'][2],font=s['font']))
    result=[];audit=[]
    for col in (0,1):
        cs=[c.copy() for c in chars if (c['x']>=300)==bool(col)]
        if not col:
            # The first section starts below the title and author credits.
            heads=[c['y'] for c in cs if c['font'].startswith('SFBX')]
            if heads:cs=[c for c in cs if c['y']>=min(heads)-.1]
        # Musical accidentals are superscripts in a different font.
        for c in cs:
            if c['t'] in '♯♭':
                near=[a for a in cs if a['font'].startswith('SFBX') and abs(a['x']-c['x'])<22 and abs(a['y']-c['y'])<6]
                if near:c['y']=min(near,key=lambda a:abs(a['x']-c['x']))['y'];c['font']='SFBX1000'
        # Repeat signs are two stacked colons: keep just the lower colon as a bar.
        repeats=[c for c in cs if c['t']==':' and c['font'] in ('CMSS10','CMR10')]
        for c in repeats:
            if any(abs(a['x']-c['x'])<.2 and 8< c['y']-a['y'] <11 for a in repeats):
                c['t']='|:' if c['x']<(115 if col==0 else 325) else ':|';c['y']+=.5;c['font']='repeat'
            else:c['t']=''
        cs=[c for c in cs if c['t']]
        lines=[]
        for c in sorted(cs,key=lambda c:c['y']):
            if lines and abs(lines[-1]['y']-c['y'])<1.6:lines[-1]['chars'].append(c)
            else:lines.append({'y':c['y'],'chars':[c]})
        for line in lines:
            line['chars'].sort(key=lambda c:c['x'])
            # Join glyphs by actual geometric gaps, not PDF reading-order guesses.
            seq=[];last=None
            for c in line['chars']:
                if last and c['x']-last['end']>1.6 and not last['t'].endswith(' ') and not c['t'].startswith(' '):
                    seq.append(dict(t=' ',x=last['end'],end=c['x'],font=last['font']))
                seq.append(c);last=c
            line['chars']=seq
            line['text']=''.join(c['t'] for c in seq).strip()
            line['chords']=[]
            # Read bold chord tokens separately from section labels and lyric letters.
            text=''.join(c['t'] if c['font'].startswith('SFBX') else ' ' for c in seq)
            for match in re.finditer(r'\S+',text):
                token=normalize(match.group())
                if CHORD.fullmatch(token):
                    line['chords'].append((seq[match.start()]['x'],token.strip('()'),match.start(),match.end()))
            line['heading']=bool(re.match(r'^(Instrumental|Introdução|Verso|Refrão|Pré-Refrão|Ponte|Final)\b',line['text']))
        consumed=set();insertions=collections.defaultdict(list)
        for i,line in enumerate(lines):
            if not line['chords'] or line['heading']:continue
            # Chords positioned above the following sung line.
            target=next((j for j in range(i+1,min(i+3,len(lines))) if 6<lines[j]['y']-line['y']<14 and not lines[j]['heading'] and any(c['font'].startswith(('SFRM','SFTI')) and c['t'].isalpha() for c in lines[j]['chars'])),None)
            if target is not None:
                insertions[target].extend((x,ch) for x,ch,_,_ in line['chords']);consumed.add(i)
            else:
                # Instrumental sequences; retain repeats and section annotations.
                replacements={start:(end,'['+ch+']') for _,ch,start,end in line['chords']}
                text='';k=0
                while k<len(line['chars']):
                    if k in replacements:
                        end,token=replacements[k];text+=token;k=end
                    else:text+=line['chars'][k]['t'];k+=1
                line['text']=text.strip()
        for i,line in enumerate(lines):
            if i in consumed:continue
            text=line['text']
            if insertions[i]:
                charsline=line['chars'];at=collections.defaultdict(str)
                for x,ch in insertions[i]:
                    pos=min(range(len(charsline)),key=lambda j:abs(charsline[j]['x']-x))
                    while pos<len(charsline) and charsline[pos]['t'].isspace():pos+=1
                    at[pos]+='['+ch+']'
                text=''.join(at[j]+c['t'] for j,c in enumerate(charsline))+at[len(charsline)]
                text=text.strip()
            if not text or text in ('|:',':|'):continue
            if line['heading']:text=text.upper()
            # Whitespace created only by layout does not carry musical meaning.
            text=re.sub(r' +',' ',text)
            result.append(text)
            audit.append({'column':col,'y':round(line['y'],2),'text':text})
    return result,audit

def main():
    pages=json.loads((ROOT/'fontes/paginas-cancioneiro.json').read_text())
    pdf=pymupdf.open(ROOT/'fontes/originais/1meY-LcWJPKMDpctgw6hLV9V13YNs0wbD.pdf')
    reports={}
    for item in pages:
        lines,audit=extract(pdf[item['pagina_pdf']-1]);reports[item['slug']]=audit
        path=ROOT/'docs/musicas'/item['slug']/'cifra.md'
        if path.exists() and MARK not in path.read_text():continue
        # Os últimos símbolos nestas páginas são diagramas de digitação.
        if item['slug'] in ('cantar-de-emigracao', 'ondas-do-mar'):
            cutoff = next((i for i,t in enumerate(lines) if '•' in t or '◦' in t or t.strip() == '××'), len(lines))
            if cutoff < len(lines): lines = lines[:max(0,cutoff-1)]
        body='\n\n'.join(lines)
        path.write_text(f'# {item["titulo"]} — cifra\n\n{MARK}\n\n<div class="chords" data-source-page="{item["pagina_pdf"]}">\n\n{body}\n\n</div>\n')
    (ROOT/'fontes/cifras-extraidas.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
