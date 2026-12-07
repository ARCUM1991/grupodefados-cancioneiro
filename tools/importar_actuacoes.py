"""Gera o catálogo de actuações a partir do inventário público da Drive."""
import concurrent.futures
import json
import re
import unicodedata
import urllib.request
import io
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def slug(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')

def main():
    folders = json.loads((ROOT/'fontes/actuacoes-inventario.json').read_text())
    events=[]
    for folder in folders:
        match=re.match(r'\[(\d{4})/(\d{2})/(\d{2})\]\s*(.*)',folder['nome'])
        date='-'.join(match.groups()[:3]) if match else ''
        title=match[4] if match else 'Arquivo histórico'
        ident=(date+'-' if date else '')+slug(title)
        photos=[f for f in folder['ficheiros'] if Path(f['nome']).suffix.lower() in ('.jpg','.jpeg','.png','.heic')]
        events.append(dict(slug=ident,titulo=title,data=date,ano=date[:4] or 'arquivo',origem=folder['url'],fotos=photos,ficheiros=folder['ficheiros']))
    image_dir=ROOT/'docs/_assets/images/actuacoes'
    image_dir.mkdir(parents=True,exist_ok=True)
    files={f['id']:f for e in events for f in e['fotos']}
    def download(f):
        path=image_dir/(f['id']+'.jpg')
        if path.exists():return
        for attempt in range(3):
            try:
                with urllib.request.urlopen('https://drive.google.com/thumbnail?id='+f['id']+'&sz=w960',timeout=30) as r:
                    data=r.read()
                if not data.startswith(b'\xff\xd8'):
                    converted=io.BytesIO()
                    Image.open(io.BytesIO(data)).convert('RGB').save(converted,format='JPEG',quality=88)
                    data=converted.getvalue()
                path.write_bytes(data)
                return
            except Exception:
                if attempt==2:raise
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for i,_ in enumerate(pool.map(download,files.values()),1):
            if i%100==0:print(f'{i}/{len(files)} fotografias',flush=True)
    (ROOT/'catalogo/actuacoes.json').write_text(json.dumps(events,ensure_ascii=False,indent=2))
    for e in events:
        path=ROOT/'docs/actuacoes'/e['ano']/e['slug']/'index.md'
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('---\ntitle: '+json.dumps(e['titulo'],ensure_ascii=False)+'\nhide: [toc]\n---\n\n{{ pagina_actuacao('+repr(e['slug'])+') }}\n')
    print(len(events),'álbuns;',len(files),'fotografias',flush=True)

if __name__=='__main__':main()
