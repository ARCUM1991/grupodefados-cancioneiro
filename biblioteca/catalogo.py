"""Catálogo: a fonte de verdade sobre músicas e ficheiros.

Estrutura em disco (por omissão em ``catalogo/``):

    config.yaml          endereço base e tipo de armazenamento
    instrumentos.yaml    vocabulário fechado: slug -> nome a mostrar
    colecoes.yaml        material que não pertence a uma música
    musicas/<slug>.yaml  uma música por ficheiro
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

TIPOS = ("partitura", "guia", "audio", "tablatura", "outro")
ESTADOS = ("repertorio", "arquivo", "labs", "por-classificar")
# De onde vem a música (independente do estado). Vazio = por classificar.
CLASSIFICACOES = ("original", "arranjo", "versao", "terceira-parte", "lab")
VOZES = ("baixo", "medio-baixo", "medio-alto", "alto")
CAMPOS_FICHA = ("tonalidade", "tempo", "musica", "letra", "arranjo", "estreia")
# Formatos que a partitura interactiva (alphaTab) sabe ler: MusicXML e Guitar Pro.
EXTENSOES_INTERACTIVA = ("musicxml", "xml", "mxl", "gp", "gpx", "gp3", "gp4", "gp5")

_CAMPOS_MUSICA = {
    "slug", "titulo", "estado", "classificacao", "nomes_alternativos", "pagina", "ficha", "ficheiros", "drive",
    "partitura_interactiva", "instrumental",
}  # fmt: skip
_SEGMENTO = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_FICHEIRO = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[a-z0-9]{1,8})?$")
_SLUG = _SEGMENTO


def slug_valido(slug: str) -> bool:
    return bool(_SLUG.match(slug))


class ErroCatalogo(Exception):
    """O catálogo não pôde ser lido."""


@dataclass
class Ficheiro:
    tipo: str
    titulo: str
    caminho: str
    instrumento: Optional[str] = None
    voz: Optional[str] = None
    origem: Optional[str] = None

    @property
    def extensao(self) -> str:
        nome = self.caminho.rsplit("/", 1)[-1]
        return nome.rsplit(".", 1)[-1].lower() if "." in nome else ""


@dataclass
class Musica:
    slug: str
    titulo: str
    estado: str = "por-classificar"
    classificacao: str = ""
    nomes_alternativos: list[str] = field(default_factory=list)
    ficha: dict = field(default_factory=dict)
    ficheiros: list[Ficheiro] = field(default_factory=list)
    drive: list[str] = field(default_factory=list)
    pagina: str = ""
    # caminho de um dos ficheiros, mostrado como partitura interactiva (biblioteca/interactiva.py)
    partitura_interactiva: str = ""
    # sem letra: a página não pede a letra e a música não entra em «Letras em falta»
    instrumental: bool = False

    def __post_init__(self) -> None:
        if not self.pagina:
            self.pagina = f"musicas/{self.slug}/index.md"


@dataclass
class Colecao:
    slug: str
    titulo: str
    descricao: str = ""
    ficheiros: list[Ficheiro] = field(default_factory=list)


@dataclass
class Catalogo:
    config: dict = field(default_factory=dict)
    instrumentos: dict[str, str] = field(default_factory=dict)
    musicas: dict[str, Musica] = field(default_factory=dict)
    colecoes: dict[str, Colecao] = field(default_factory=dict)
    # slug -> nome do ficheiro de onde veio (para validar a correspondência)
    origem_ficheiros: dict[str, str] = field(default_factory=dict)


# --------------------------------------------------------------------- leitura


def _ler_yaml(caminho: Path):
    try:
        with caminho.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ErroCatalogo(f"{caminho}: YAML inválido: {e}") from e


def _ficheiro(dados, onde: str) -> Ficheiro:
    if not isinstance(dados, dict):
        raise ErroCatalogo(f"{onde}: cada ficheiro tem de ser um mapa")
    em_falta = [c for c in ("tipo", "titulo", "caminho") if not dados.get(c)]
    if em_falta:
        raise ErroCatalogo(f"{onde}: ficheiro sem {', '.join(em_falta)}")
    desconhecidos = set(dados) - {
        "tipo",
        "titulo",
        "caminho",
        "instrumento",
        "voz",
        "origem",
    }
    if desconhecidos:
        raise ErroCatalogo(
            f"{onde}: campos desconhecidos no ficheiro: {', '.join(sorted(desconhecidos))}"
        )
    return Ficheiro(
        tipo=str(dados["tipo"]),
        titulo=str(dados["titulo"]),
        caminho=str(dados["caminho"]),
        instrumento=dados.get("instrumento"),
        voz=dados.get("voz"),
        origem=dados.get("origem"),
    )


def _musica(dados, caminho: Path) -> Musica:
    if not isinstance(dados, dict):
        raise ErroCatalogo(f"{caminho}: tem de ser um mapa")
    for campo in ("slug", "titulo"):
        if not dados.get(campo):
            raise ErroCatalogo(f"{caminho}: falta '{campo}'")
    # Recusar o que não conhecemos: ao regravar o ficheiro seria perdido em silêncio.
    desconhecidos = set(dados) - _CAMPOS_MUSICA
    if desconhecidos:
        raise ErroCatalogo(
            f"{caminho}: campos desconhecidos: {', '.join(sorted(desconhecidos))}"
        )
    return Musica(
        slug=str(dados["slug"]),
        titulo=str(dados["titulo"]),
        estado=str(dados.get("estado") or "por-classificar"),
        classificacao=str(dados.get("classificacao") or ""),
        nomes_alternativos=[str(n) for n in dados.get("nomes_alternativos") or []],
        ficha={k: v for k, v in (dados.get("ficha") or {}).items() if v not in (None, "")},
        ficheiros=[_ficheiro(f, str(caminho)) for f in dados.get("ficheiros") or []],
        drive=[str(d) for d in dados.get("drive") or []],
        pagina=str(dados.get("pagina") or ""),
        partitura_interactiva=str(dados.get("partitura_interactiva") or ""),
        instrumental=bool(dados.get("instrumental")),
    )


def carregar(raiz: Path | str = "catalogo") -> Catalogo:
    raiz = Path(raiz)
    if not raiz.is_dir():
        raise ErroCatalogo(f"{raiz}: pasta do catálogo não encontrada")

    cat = Catalogo()
    cat.config = _ler_yaml(raiz / "config.yaml") if (raiz / "config.yaml").exists() else {}
    cat.config = cat.config or {}

    instrumentos = raiz / "instrumentos.yaml"
    if instrumentos.exists():
        dados = _ler_yaml(instrumentos) or {}
        if not isinstance(dados, dict):
            raise ErroCatalogo(f"{instrumentos}: tem de ser um mapa slug -> nome")
        cat.instrumentos = {str(k): str(v) for k, v in dados.items()}

    colecoes = raiz / "colecoes.yaml"
    if colecoes.exists():
        dados = _ler_yaml(colecoes) or {}
        if not isinstance(dados, dict):
            raise ErroCatalogo(f"{colecoes}: tem de ser um mapa slug -> colecção")
        for slug, c in dados.items():
            c = c or {}
            cat.colecoes[str(slug)] = Colecao(
                slug=str(slug),
                titulo=str(c.get("titulo") or slug),
                descricao=str(c.get("descricao") or ""),
                ficheiros=[
                    _ficheiro(f, f"{colecoes} [{slug}]") for f in c.get("ficheiros") or []
                ],
            )

    pasta = raiz / "musicas"
    if pasta.is_dir():
        for caminho in sorted(pasta.glob("*.yaml")):
            musica = _musica(_ler_yaml(caminho), caminho)
            if musica.slug in cat.musicas:
                raise ErroCatalogo(f"{caminho}: slug '{musica.slug}' repetido")
            cat.musicas[musica.slug] = musica
            cat.origem_ficheiros[musica.slug] = caminho.stem
    return cat


# ------------------------------------------------------------------- validação


def caminho_valido(caminho: str) -> bool:
    if not caminho or caminho.startswith("/") or caminho.endswith("/"):
        return False
    partes = caminho.split("/")
    if len(partes) < 2:
        return False
    return all(_SEGMENTO.match(p) for p in partes[:-1]) and bool(
        _FICHEIRO.match(partes[-1])
    )


def _validar_ficheiro(f: Ficheiro, onde: str, cat: Catalogo, prefixo: str) -> list[str]:
    erros = []
    if f.tipo not in TIPOS:
        erros.append(f"{onde}: tipo '{f.tipo}' inválido (use {', '.join(TIPOS)})")
    if not caminho_valido(f.caminho):
        erros.append(
            f"{onde}: caminho '{f.caminho}' inválido (só minúsculas, dígitos e hífens, "
            "sem acentos, espaços, '..' nem barra inicial)"
        )
    elif prefixo and not f.caminho.startswith(prefixo):
        erros.append(f"{onde}: caminho '{f.caminho}' devia começar por '{prefixo}'")
    if f.instrumento is not None and f.instrumento not in cat.instrumentos:
        erros.append(
            f"{onde}: instrumento '{f.instrumento}' não está em instrumentos.yaml"
        )
    if f.tipo == "guia" and not f.instrumento:
        erros.append(f"{onde}: a guia '{f.titulo}' não tem instrumento")
    if f.voz is not None:
        if f.voz not in VOZES:
            erros.append(f"{onde}: voz '{f.voz}' inválida (use {', '.join(VOZES)})")
        if f.instrumento != "vozes":
            erros.append(f"{onde}: 'voz' só faz sentido com instrumento 'vozes'")
    return erros


def _validar_interactiva(m: Musica, onde: str) -> list[str]:
    alvo = next((f for f in m.ficheiros if f.caminho == m.partitura_interactiva), None)
    if alvo is None:
        return [f"{onde}: partitura_interactiva '{m.partitura_interactiva}' não é nenhum dos ficheiros da música"]
    if alvo.extensao not in EXTENSOES_INTERACTIVA:
        return [
            f"{onde}: partitura_interactiva tem de ser {', '.join(EXTENSOES_INTERACTIVA)} "
            f"(é .{alvo.extensao}; um .mscz exporta-se para MusicXML no MuseScore)"
        ]
    return []


def musica_da_pagina(cat: Catalogo, caminho: str) -> Musica | None:
    """A música cuja página é ``caminho`` (relativo a docs/): as de musicas/ e as
    que vivem noutro sítio (``pagina:`` no catálogo, como as do Labs)."""
    return next((m for m in cat.musicas.values() if m.pagina == caminho), None)


def validar(cat: Catalogo) -> list[str]:
    """Devolve a lista de erros; vazia se o catálogo estiver válido."""
    erros: list[str] = []
    vistos: dict[str, str] = {}

    for slug, nome in cat.instrumentos.items():
        if not _SLUG.match(slug):
            erros.append(f"instrumentos.yaml: slug '{slug}' inválido")

    for slug, m in cat.musicas.items():
        onde = f"musicas/{cat.origem_ficheiros.get(slug, slug)}.yaml"
        if not _SLUG.match(slug):
            erros.append(f"{onde}: slug '{slug}' inválido")
        if cat.origem_ficheiros.get(slug, slug) != slug:
            erros.append(f"{onde}: o slug '{slug}' não coincide com o nome do ficheiro")
        if m.estado not in ESTADOS:
            erros.append(f"{onde}: estado '{m.estado}' inválido (use {', '.join(ESTADOS)})")
        if m.classificacao and m.classificacao not in CLASSIFICACOES:
            erros.append(
                f"{onde}: classificação '{m.classificacao}' inválida (use {', '.join(CLASSIFICACOES)})"
            )
        for campo in m.ficha:
            if campo not in CAMPOS_FICHA:
                erros.append(
                    f"{onde}: campo de ficha '{campo}' desconhecido "
                    f"(use {', '.join(CAMPOS_FICHA)})"
                )
        if not m.pagina.endswith(".md") or m.pagina.startswith("/") or ".." in m.pagina:
            erros.append(f"{onde}: página '{m.pagina}' inválida")
        for f in m.ficheiros:
            erros += _validar_ficheiro(f, onde, cat, f"musicas/{slug}/")
            if f.caminho in vistos:
                erros.append(
                    f"{onde}: caminho '{f.caminho}' repetido (também em {vistos[f.caminho]})"
                )
            vistos[f.caminho] = onde
        if m.partitura_interactiva:
            erros += _validar_interactiva(m, onde)

    for slug, c in cat.colecoes.items():
        onde = f"colecoes.yaml [{slug}]"
        if not _SLUG.match(slug):
            erros.append(f"{onde}: slug inválido")
        for f in c.ficheiros:
            erros += _validar_ficheiro(f, onde, cat, "")
            if f.caminho.startswith("musicas/"):
                erros.append(f"{onde}: caminho '{f.caminho}' pertence a uma música")
            if f.caminho in vistos:
                erros.append(
                    f"{onde}: caminho '{f.caminho}' repetido (também em {vistos[f.caminho]})"
                )
            vistos[f.caminho] = onde
    return erros


# --------------------------------------------------------------------- escrita


def _ficheiro_para_dict(f: Ficheiro) -> dict:
    d = {"tipo": f.tipo}
    if f.instrumento:
        d["instrumento"] = f.instrumento
    if f.voz:
        d["voz"] = f.voz
    d["titulo"] = f.titulo
    d["caminho"] = f.caminho
    if f.origem:
        d["origem"] = f.origem
    return d


def musica_para_dict(m: Musica) -> dict:
    d: dict = {"slug": m.slug, "titulo": m.titulo, "estado": m.estado}
    if m.classificacao:
        d["classificacao"] = m.classificacao
    if m.instrumental:
        d["instrumental"] = True
    if m.nomes_alternativos:
        d["nomes_alternativos"] = list(m.nomes_alternativos)
    if m.pagina != f"musicas/{m.slug}/index.md":
        d["pagina"] = m.pagina
    if m.ficha:
        d["ficha"] = {k: m.ficha[k] for k in CAMPOS_FICHA if k in m.ficha}
    if m.ficheiros:
        d["ficheiros"] = [_ficheiro_para_dict(f) for f in m.ficheiros]
    if m.drive:
        d["drive"] = list(m.drive)
    if m.partitura_interactiva:
        d["partitura_interactiva"] = m.partitura_interactiva
    return d


def guardar_musica(raiz: Path | str, musica: Musica) -> Path:
    destino = Path(raiz) / "musicas" / f"{musica.slug}.yaml"
    if not slug_valido(musica.slug):
        raise ErroCatalogo(f"slug '{musica.slug}' inválido")
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = yaml.safe_dump(
        musica_para_dict(musica),
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=100,
    )
    # Escrever ao lado e trocar: uma interrupção nunca deixa o ficheiro a meio.
    temporario = destino.with_suffix(".yaml.tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, destino)
    return destino
