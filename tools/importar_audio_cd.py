"""Importar o ZIP do CD: python tools/importar_audio_cd.py caminho.zip. Requer ffmpeg e ffprobe."""
import zipfile,pathlib,yaml,subprocess,json,array,math,sys
root=pathlib.Path(__file__).resolve().parents[1]
p=root/'catalogo/discografia.yaml'
d=yaml.safe_load(p.read_text())
z=zipfile.ZipFile(sys.argv[1])
for i,f in enumerate(d['albuns'][0]['faixas'],1):
    entry=next(n for n in z.namelist() if pathlib.PurePosixPath(n).name.startswith(f'{i:02} '))
    rel=f'material/audio/serenata-1992/{f["slug"]}.mp3'
    dest=root/'docs'/rel; dest.write_bytes(z.read(entry))
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(dest)]))
    f['audio']=rel; f['duracao']=f'{int(duration)//60}:{int(duration)%60:02}'
    from analisar_andamento import analisar
    dest.with_suffix('.json').write_text(json.dumps(analisar(dest),ensure_ascii=False))
    print(i,f['titulo'],f['duracao'],flush=True)
p.write_text(yaml.safe_dump(d,allow_unicode=True,sort_keys=False))
