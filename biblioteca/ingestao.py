"""Ingestão: de ficheiros (vindos da Drive ou do disco) para o armazenamento e o catálogo.

Dois passos: ``propor`` decide, para cada ficheiro, o tipo, o instrumento, o
título e o caminho no armazenamento, sem tocar em nada; ``aplicar`` carrega os
ficheiros e actualiza o catálogo.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import catalogo as _catalogo
from .armazenamento import JaExiste
from .catalogo import Catalogo, Ficheiro, Musica
from .nomes import nome_blob, separar_extensao, slugificar

EXT_AUDIO = {"mp3", "m4a", "aac", "wav", "ogg", "oga", "flac"}
EXT_PARTITURA = {
    "pdf", "png", "jpg", "jpeg", "mscz", "mscx", "musicxml", "mxl", "xml", "sib", "mid", "midi",
}  # fmt: skip
# Ficheiros de sistema que aparecem em pastas partilhadas e não são material.
IGNORAR_NOMES = {".ds_store", "thumbs.db", "desktop.ini"}
EXT_TABLATURA = {"gp", "gp3", "gp4", "gp5", "gpx", "tg", "ptb"}

# Palavras no nome de um ficheiro que identificam o instrumento (por slug do nome).
_ALIASES = {
    "sax": "saxofone",
    "saxofone": "saxofone",
    "guitarra": "guitarras",
    "guitarras": "guitarras",
    "viola": "guitarras",
    "contrabaixo": "contra-baixo",
    "contra": "contra-baixo",
    "pandeireta": "pandeiretas",
    "estandarte": "estandartes",
    "voz": "vozes",
    "acordeon": "acordeao",
    "violoncelo": "violoncelo",
    "violoncello": "violoncelo",
    "cello": "violoncelo",
}
# Expressões de várias palavras (por slug) que identificam um instrumento.
_ALIASES_COMPOSTOS = {"baixo-acustico": "contra-baixo"}
# Abreviaturas de vozes usadas sozinhas no nome ("ai coração - MB").
_VOZES_ABREV = {"b": "baixo", "mb": "medio-baixo", "ma": "medio-alto", "a": "alto"}
VOZ_NOME = {
    "baixo": "Baixos",
    "medio-baixo": "Médios baixos",
    "medio-alto": "Médios altos",
    "alto": "Altos",
}
# Nomes que a câmara do telemóvel dá aos ficheiros: não dizem nada a quem lê.
_NOME_CAMARA = re.compile(r"^(img|vid|mov|dsc|pxl|wa)[\s_-]*\d", re.I)
# As vozes compostas primeiro, para "médio baixo" não ser lido como "baixo".
_VOZES = (
    ("medio-baixo", "medio-baixo"),
    ("medio-alto", "medio-alto"),
    ("baixo", "baixo"),
    ("alto", "alto"),
)

MODELO_PAGINA = """# {titulo}

{{{{ ficha() }}}}

{{{{ material() }}}}

## Letra

<!-- Letra da música. A cifra vai em cifra.md, ao lado deste ficheiro, e aparece no topo da página. -->

## Notas

<!-- Histórias, notas de autor e de ensaiador. -->
"""


@dataclass
class Proposta:
    origem: Path
    origem_drive: Optional[str]
    tipo: str
    instrumento: Optional[str]
    voz: Optional[str]
    titulo: str
    caminho: str
    ignorar: str = ""  # motivo, se o ficheiro não for para carregar


def _tokens(texto: str) -> list[str]:
    return slugificar(texto).split("-")


def _instrumento_no_nome(nome: str, cat: Catalogo) -> Optional[str]:
    slug = slugificar(nome)
    tokens = slug.split("-")
    for instr in cat.instrumentos:
        if instr in tokens or (("-" in instr) and instr in slug):
            return instr
    for palavra, instr in _ALIASES.items():
        if palavra in tokens and instr in cat.instrumentos:
            return instr
    for expressao, instr in _ALIASES_COMPOSTOS.items():
        if expressao in slug and instr in cat.instrumentos:
            return instr
    return None


# Assinaturas no início do ficheiro, para ficheiros da Drive sem extensão no nome.
def extensao_por_conteudo(caminho: Path) -> str:
    """'mp4', 'mov', 'm4a', 'mp3', 'pdf', … ou '' se não se reconhecer."""
    with caminho.open("rb") as f:
        cab = f.read(64)
    if cab.startswith(b"%PDF"):
        return "pdf"
    if cab.startswith(b"ID3") or cab[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "mp3"
    if cab[:2] in (b"\xff\xf1", b"\xff\xf9"):
        return "aac"
    if cab.startswith(b"\x89PNG"):
        return "png"
    if cab.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if cab.startswith(b"OggS"):
        return "ogg"
    if cab.startswith(b"RIFF") and cab[8:12] == b"WAVE":
        return "wav"
    if cab.startswith(b"RIFF") and cab[8:12] == b"AVI ":
        return "avi"
    if cab[4:8] == b"ftyp":
        marca = cab[8:12]
        if marca == b"qt  ":
            return "mov"
        if marca in (b"M4A ", b"M4B "):
            return "m4a"
        if marca.startswith(b"3g"):
            return "3gp"
        return "mp4"
    return ""


def _voz(nome: str) -> Optional[str]:
    tokens = _tokens(nome)
    # abreviatura sozinha ("MB") ou depois de um travessão ("ai coração - B")
    m = re.search(r"(?:^|[-–]\s*)(b|mb|ma|a)\s*$", nome.strip(), re.I)
    if m:
        return _VOZES_ABREV[m.group(1).lower()]
    # singular: "[Baixos]Sonho" e "medios_baixos" contam como "baixo" e "medio-baixo"
    singular = "-".join(t[:-1] if t.endswith("s") else t for t in tokens)
    slug = f"-{singular}-"
    for padrao, voz in _VOZES:
        if f"-{padrao}-" in slug:
            return voz
    return None


def _titulo(base: str, slug_musica: str) -> str:
    """Tira o nome da música do início ('Essenciasung - Trompete 1' -> 'Trompete 1')."""
    for sep in (" - ", " – ", "_-_"):
        if sep in base:
            esquerda, direita = base.split(sep, 1)
            if slugificar(esquerda)[:4] == slug_musica.replace("-", "")[:4] or slugificar(
                esquerda
            ).startswith(slug_musica[:4]):
                return direita.strip() or base
    limpo = re.sub(r"[_]+", " ", base).strip()
    return limpo or base


def _subpastas(origem: str) -> list[str]:
    """Pastas entre a pasta da música e o ficheiro."""
    partes = origem.split("/")
    inicio = 3 if slugificar(partes[0]) == "guias" and len(partes) > 3 else 2
    return partes[inicio:-1]


def titulo_generico(titulo: str) -> bool:
    t = titulo.strip()
    return bool(_NOME_CAMARA.match(t)) or t.isdigit() or slugificar(t) in _VOZES_ABREV


def afinar_titulos(itens: list) -> None:
    """Dá títulos legíveis a ficheiros com nomes de câmara ou só números.

    Cada item tem ``titulo``, ``instrumento``, ``voz`` e a origem na Drive em
    ``origem`` (ficheiro do catálogo) ou ``origem_drive`` (proposta).
    """
    def origem(i):
        return getattr(i, "origem_drive", None) or getattr(i, "origem", None) or ""

    def ext(i):
        o = origem(i).split("/")[-1]
        e = separar_extensao(o)[1]
        if not e and getattr(i, "caminho", ""):
            e = separar_extensao(i.caminho.split("/")[-1])[1]
        return e

    grupos: dict[tuple, list] = {}
    for i in itens:
        if not titulo_generico(i.titulo):
            continue
        subpastas = _subpastas(origem(i))
        if i.voz:
            rotulo = VOZ_NOME[i.voz]
        elif subpastas:
            rotulo = subpastas[-1]
        elif ext(i) in {"jpg", "jpeg", "png", "gif", "webp"}:
            rotulo = "Página"
        elif ext(i) in EXT_AUDIO:
            rotulo = "Áudio"
        else:
            rotulo = "Vídeo"
        grupos.setdefault((i.instrumento, rotulo), []).append(i)

    for (_, rotulo), membros in grupos.items():
        membros.sort(key=origem)
        if len(membros) == 1 and not membros[0].titulo.strip().isdigit():
            membros[0].titulo = rotulo
            continue
        for n, i in enumerate(membros, 1):
            numero = i.titulo.strip() if i.titulo.strip().isdigit() else str(n)
            i.titulo = f"{rotulo} {numero}"


def _hash(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def classificar(origem_drive: str, cat: Catalogo) -> tuple[str, Optional[str], Optional[str]]:
    """(tipo, instrumento, voz) a partir do caminho de origem na Drive."""
    partes = origem_drive.split("/")
    nome = partes[-1]
    base, ext = separar_extensao(nome)
    pastas = [slugificar(p) for p in partes[:-1]]
    em_tablaturas = "tablaturas" in pastas or ext in EXT_TABLATURA

    instrumento = None
    if pastas and pastas[0] == "guias" and len(pastas) > 1 and pastas[1] in cat.instrumentos:
        instrumento = pastas[1]
    if instrumento is None:
        instrumento = _instrumento_no_nome(base, cat)

    if em_tablaturas or {"tab", "tablatura", "tablaturas"} & set(_tokens(base)):
        return "tablatura", instrumento, None
    if instrumento:
        voz = None
        if instrumento == "vozes":
            # o nome do ficheiro, ou uma subpasta ("Festa dos Vencidos/Baixos/1.MOV")
            voz = _voz(base) or next(
                (v for v in (_voz(p) for p in reversed(partes[3:-1])) if v), None
            )
        return "guia", instrumento, voz
    if ext in EXT_AUDIO:
        return "audio", None, None
    if ext in EXT_PARTITURA:
        return "partitura", None, None
    return "outro", None, None


def _caminho(slug: str, tipo: str, instrumento: Optional[str], nome: str) -> str:
    ficheiro = nome_blob(nome)
    if tipo == "guia":
        return f"musicas/{slug}/guias/{instrumento}/{ficheiro}"
    if tipo == "tablatura":
        meio = f"tablaturas/{instrumento}" if instrumento else "tablaturas"
        return f"musicas/{slug}/{meio}/{ficheiro}"
    pasta = {"partitura": "partitura", "audio": "audio"}.get(tipo, "outros")
    return f"musicas/{slug}/{pasta}/{ficheiro}"


def _desambiguar(caminho: str, ocupados: set[str]) -> str:
    if caminho not in ocupados:
        return caminho
    pasta, nome = caminho.rsplit("/", 1)
    base, ext = separar_extensao(nome)
    n = 2
    while True:
        novo = f"{pasta}/{base}-{n}" + (f".{ext}" if ext else "")
        if novo not in ocupados:
            return novo
        n += 1


def propor(slug: str, ficheiros: list[tuple[Path, str]], cat: Catalogo) -> list[Proposta]:
    """Propõe o destino de cada ficheiro. ``ficheiros`` é (ficheiro local, origem na Drive)."""
    musica = cat.musicas.get(slug)
    ja_ingeridos = {f.origem for f in musica.ficheiros if f.origem} if musica else set()
    ocupados = {f.caminho for m in cat.musicas.values() for f in m.ficheiros}
    vistos: dict[str, str] = {}
    propostas = []

    for local, origem in sorted(ficheiros, key=lambda par: par[1]):
        nome = origem.split("/")[-1]
        if not separar_extensao(nome)[1]:
            # A Drive guarda alguns ficheiros sem extensão no nome.
            ext = extensao_por_conteudo(local)
            if ext:
                nome = f"{nome}.{ext}"
                origem_tipo = f"{origem}.{ext}"
            else:
                origem_tipo = origem
        else:
            origem_tipo = origem
        tipo, instrumento, voz = classificar(origem_tipo, cat)
        base, _ = separar_extensao(nome)
        p = Proposta(
            origem=local,
            origem_drive=origem,
            tipo=tipo,
            instrumento=instrumento,
            voz=voz,
            titulo=_titulo(base, slug),
            caminho="",
        )
        if nome.lower() in IGNORAR_NOMES or nome.startswith("."):
            p.ignorar = "ficheiro de sistema"
        elif origem in ja_ingeridos:
            p.ignorar = "já está no catálogo"
        else:
            marca = _hash(local)
            if marca in vistos:
                p.ignorar = f"conteúdo igual a '{vistos[marca]}'"
            else:
                vistos[marca] = nome
        if not p.ignorar:
            p.caminho = _desambiguar(_caminho(slug, tipo, instrumento, nome), ocupados)
            ocupados.add(p.caminho)
        propostas.append(p)
    afinar_titulos([p for p in propostas if not p.ignorar])
    return propostas


def tabela(propostas: list[Proposta]) -> str:
    linhas = []
    for p in propostas:
        if p.ignorar:
            linhas.append(f"  IGNORAR  {p.origem_drive}  ({p.ignorar})")
        else:
            quem = p.instrumento or "-"
            if p.voz:
                quem += f"/{p.voz}"
            linhas.append(
                f"  {p.tipo:<9} {quem:<18} {p.titulo!r}\n"
                f"           de: {p.origem_drive}\n"
                f"           para: {p.caminho}"
            )
    return "\n".join(linhas)


def aplicar(
    propostas: list[Proposta],
    slug: str,
    cat: Catalogo,
    armazem,
    raiz_catalogo: Path,
    raiz_docs: Path,
    titulo: Optional[str] = None,
    pastas: Optional[list[str]] = None,
) -> Musica:
    """Carrega os ficheiros e actualiza o catálogo e a página. Devolve a música."""
    if not _catalogo.slug_valido(slug):
        raise ValueError(f"slug '{slug}' inválido")
    musica = cat.musicas.get(slug)
    if musica is None:
        if not titulo:
            raise ValueError(f"a música '{slug}' não existe no catálogo; indique o título")
        musica = Musica(slug=slug, titulo=titulo)
        cat.musicas[slug] = musica
        cat.origem_ficheiros[slug] = slug

    # Validar tudo antes do primeiro envio: os ficheiros enviados não se apagam.
    for p in propostas:
        if not p.ignorar and not (
            _catalogo.caminho_valido(p.caminho) and p.caminho.startswith(f"musicas/{slug}/")
        ):
            raise ValueError(f"caminho proposto inválido: '{p.caminho}'")

    conhecidos = {f.caminho for f in musica.ficheiros}
    for p in propostas:
        if p.ignorar or p.caminho in conhecidos:
            continue
        ocupados = {f.caminho for m in cat.musicas.values() for f in m.ficheiros}
        while True:
            try:
                armazem.carregar(p.origem, p.caminho)
                break
            except JaExiste:
                # Ficou lá de uma ingestão interrompida ou nunca revista.
                if armazem.mesmo_conteudo(p.origem, p.caminho):
                    break  # é o mesmo ficheiro: adopta-se
                ocupados.add(p.caminho)
                p.caminho = _desambiguar(p.caminho, ocupados)
        musica.ficheiros.append(
            Ficheiro(
                tipo=p.tipo,
                titulo=p.titulo,
                caminho=p.caminho,
                instrumento=p.instrumento,
                voz=p.voz,
                origem=p.origem_drive,
            )
        )
        conhecidos.add(p.caminho)
        # gravar a cada ficheiro: se a carga falhar a meio, o catálogo fica certo
        _catalogo.guardar_musica(raiz_catalogo, musica)

    if pastas is not None:
        # Pastas percorridas nesta ingestão: ficam tratadas mesmo que não tenham
        # trazido nada de novo (vazias, ou só com repetidos).
        tratadas = {p.rstrip("/") for p in pastas}
        musica.drive = [d for d in musica.drive if d.rstrip("/") not in tratadas]
    else:
        origens = [f.origem for f in musica.ficheiros if f.origem]
        musica.drive = [
            d for d in musica.drive if not any(o.startswith(d.rstrip("/") + "/") for o in origens)
        ]
    _catalogo.guardar_musica(raiz_catalogo, musica)

    pagina = raiz_docs / musica.pagina
    if not pagina.exists():
        pagina.parent.mkdir(parents=True, exist_ok=True)
        pagina.write_text(MODELO_PAGINA.format(titulo=musica.titulo), encoding="utf-8")
    return musica
