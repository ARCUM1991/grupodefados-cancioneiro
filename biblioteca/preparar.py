"""Pacotes de consulta sem rede, apenas com ficheiros locais já publicados."""

import hashlib
from collections import Counter
from html import escape
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from . import actuacoes, catalogo, discografia

_FORMATOS = {"pdf": "PDF", **dict.fromkeys(catalogo.EXTENSOES_INTERACTIVA, "partitura")}


def _local(material, caminho):
    ficheiro = (material / caminho).resolve()
    if not ficheiro.is_relative_to(material) or not ficheiro.is_file():
        raise ValueError(f"O ficheiro do repertório não está no material publicado: {caminho}")
    return ficheiro


def _entradas(evento, cat, albuns, material):
    remotos = cat.config.get("drive_ficheiros", {})
    for entrada in evento["repertorio"]:
        musica = cat.musicas[entrada["slug"]]
        titulo = musica.titulo + (" (opcional)" if entrada.get("opcional") else "")
        ficheiros = []
        for f in musica.ficheiros:
            if f.extensao in _FORMATOS and f.caminho not in remotos:
                ficheiros.append((_local(material, f.caminho), f.titulo, _FORMATOS[f.extensao]))
        for album, faixa in discografia.gravacoes(albuns, musica.slug):
            if faixa.audio:
                audio = Path(faixa.audio).relative_to("material")
                ficheiros.append((_local(material, audio), f"Ouvir · {album.titulo}", "MP3"))
        yield titulo, musica.slug, ficheiros


def _indice(evento, linhas):
    """HTML autónomo, com caminhos relativos para abrir a pasta em file://."""
    titulo = escape(evento["titulo"])
    local = escape(evento.get("local", ""))
    return f"""<!doctype html>
<html lang="pt-PT"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} · ARCUM</title>
<style>
body{{font:1.1rem/1.5 system-ui,sans-serif;max-width:38rem;margin:2rem auto;padding:0 1rem;
background:#faf9f6;color:#202226;overflow-wrap:anywhere}}
h1{{line-height:1.1}}ol{{padding-left:1.6rem}}li{{margin:1rem 0;border-top:1px solid;padding-top:.7rem}}
a{{display:block;padding:.6rem 0;color:#80612e}}
@media(prefers-color-scheme:dark){{body{{background:#191c21;color:#f2efe8}}a{{color:#c9ab72}}}}
</style>
<main><p>Grupo de Fados da ARCUM · {actuacoes.data(evento)}</p>
<h1>{titulo}</h1><p>{local}</p>
<p>Mantém os ficheiros juntos na pasta extraída. Também podes abri-los pelo número da música.</p>
<ol>{''.join(linhas)}</ol></main></html>"""


def _pacote(pasta, evento, entradas, com_audio):
    tipo = "com-audio" if com_audio else "documentos"
    nome = f"arcum-{evento['data']}-{tipo}.zip"
    destino = pasta / nome
    linhas = []
    formatos = Counter()
    sem_ficheiros = []
    so_audio = []
    com_gravacao = []
    with ZipFile(destino, "w") as zip_:
        for i, (titulo, slug, ficheiros) in enumerate(entradas, 1):
            links = []
            incluidos = set()
            for caminho, descricao, formato in ficheiros:
                if formato == "MP3" and not com_audio:
                    continue
                incluidos.add(formato)
                formatos[formato] += 1
                ficheiro = f"{i:02}-{slug}-{len(links)+1}{caminho.suffix}"
                # Data fixa para que uma nova publicação não mude a versão por si só.
                zip_.writestr(ZipInfo(ficheiro), caminho.read_bytes())
                links.append(f'<a href="{ficheiro}">{escape(descricao)} · {formato}</a>')
            if not incluidos:
                sem_ficheiros.append(titulo)
            elif incluidos == {"MP3"}:
                so_audio.append(titulo)
            elif "MP3" in incluidos:
                com_gravacao.append(titulo)
            anexos = "".join(links) or "<p>Sem ficheiros nesta opção.</p>"
            linhas.append(f"<li><strong>{escape(titulo)}</strong>{anexos}</li>")
        zip_.writestr(ZipInfo("index.html"), _indice(evento, linhas))

    with destino.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    versao = digest[:8]
    tamanho = destino.stat().st_size
    mb = f"{tamanho/1_000_000:.2f}".replace(".", ",")
    descricao = " · ".join(f"{n} {f}{'s' if n > 1 and f == 'partitura' else ''}"
                           for f, n in sorted(formatos.items()))
    variante = "com áudio" if com_audio else "sem áudio"
    # Contar posições do alinhamento, não anexos. Uma música pode ter vários PDF.
    total = len(entradas)
    unidade = "música" if total == 1 else "músicas"
    conteudo = "Ficheiros" if com_audio else "Documentos"
    cobertura = [f"{conteudo} para {total - len(sem_ficheiros)} de {total} {unidade}"]
    for rotulo, titulos in [("Sem ficheiros", sem_ficheiros), ("Só áudio", so_audio), ("Também com áudio", com_gravacao)]:
        if titulos:
            cobertura.append(f"{rotulo} · {', '.join(titulos)}")
    detalhes = "".join(f"<span>{escape(linha)}</span>" for linha in cobertura)
    return (f'<a href="{nome}?v={versao}" download="{destino.stem}-{versao}.zip" '
            f'data-bytes="{tamanho}" data-sha256="{digest}">'
            f'<strong>Descarregar ZIP {variante}</strong>{detalhes}<span>{descricao}</span>'
            f'<span>{mb} MB · Versão {versao}</span></a>')


def _painel(pasta, evento, entradas):
    formatos = {formato for _, _, anexos in entradas for _, _, formato in anexos}
    if not formatos:
        return ""
    opcoes = []
    if formatos - {"MP3"}:
        opcoes.append(_pacote(pasta, evento, entradas, False))
    if "MP3" in formatos:
        opcoes.append(_pacote(pasta, evento, entradas, True))
    partitura = " A partitura requer uma aplicação compatível." if "partitura" in formatos else ""
    return (
        '<details class="recolhida preparar" data-search-exclude>'
        '<summary>Preparar concerto sem rede</summary>'
        f'<p>Inclui o alinhamento e os ficheiros indicados.{partitura} '
        'Os recursos externos e os leitores do site precisam de Internet.</p>'
        f'<div class="preparar__opcoes">{"".join(opcoes)}</div>'
        '<p role="status"></p><button type="button" class="preparar__cancelar" hidden>Cancelar</button>'
        '<p>Extrai o ZIP e abre <strong>index.html</strong> na pasta. Testa em modo de voo antes do ensaio. '
        'Para actualizar, volta a descarregar. Para remover, apaga a pasta e o ZIP.</p>'
        '<button type="button" class="preparar__limpar" hidden>Limpar histórico de pedidos</button>'
        '</details>'
    )


def publicar(site: Path):
    """Preenche o marcador no HTML já gerado, mantendo URLs relativos em subcaminhos."""
    cat = catalogo.carregar()
    albuns = discografia.carregar(Path("catalogo/discografia.yaml"))
    for evento in actuacoes.alinhamentos():
        pasta = site / actuacoes.url(evento, "").lstrip("/")
        pagina = pasta / "index.html"
        html = pagina.read_text(encoding="utf-8")
        # Com --dirty o HTML pode ainda ter o painel da versão anterior.
        antes, inicio, resto = html.partition("<!-- preparar-concerto -->")
        _, fim, depois = resto.partition("<!-- fim-preparar -->")
        if not inicio or not fim:
            raise ValueError(f"Falta o marcador para preparar o concerto em {pagina}")
        entradas = list(_entradas(evento, cat, albuns, (site / "material").resolve()))
        painel = _painel(pasta, evento, entradas)
        pagina.write_text(antes + inicio + painel + fim + depois, encoding="utf-8")
