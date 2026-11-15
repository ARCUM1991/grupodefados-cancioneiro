"""Armazenamento dos ficheiros: Azure Blob Storage, ou uma pasta local.

Os ficheiros são imutáveis: ``carregar`` recusa sobrepor. Uma versão nova
entra com nome novo.
"""

from __future__ import annotations

import base64
import filecmp
import hashlib
import mimetypes
import os
import shutil
import subprocess
from pathlib import Path

CACHE = "public, max-age=31536000, immutable"

# Tipos que o mimetypes do sistema nem sempre conhece.
_TIPOS = {
    "pdf": "application/pdf",
    "mp3": "audio/mpeg",
    "m4a": "audio/mp4",
    "wav": "audio/wav",
    "ogg": "audio/ogg",
    "mscz": "application/octet-stream",
    "aac": "audio/aac",
    "3gp": "video/3gpp",
    "mid": "audio/midi",
    "midi": "audio/midi",
    "musicxml": "application/vnd.recordare.musicxml+xml",
    "mxl": "application/vnd.recordare.musicxml",
    "xml": "application/xml",
    "sib": "application/octet-stream",
    "mp4": "video/mp4",
    "m4v": "video/mp4",
    "mov": "video/quicktime",
    "webm": "video/webm",
    "avi": "video/x-msvideo",
}


class ErroArmazenamento(Exception):
    pass


class JaExiste(ErroArmazenamento):
    pass


def tipo_conteudo(caminho: str) -> str:
    ext = caminho.rsplit(".", 1)[-1].lower() if "." in caminho else ""
    return _TIPOS.get(ext) or mimetypes.guess_type(caminho)[0] or "application/octet-stream"


def _md5_base64(caminho: Path) -> str:
    h = hashlib.md5()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return base64.b64encode(h.digest()).decode()


class Local:
    """Uma pasta no disco. Para testes e para experimentar sem Azure."""

    def __init__(self, raiz: Path | str):
        self.raiz = Path(raiz)

    def __str__(self) -> str:
        return f"pasta local {self.raiz}"

    def existe(self, caminho: str) -> bool:
        return (self.raiz / caminho).is_file()

    def carregar(self, origem: Path, caminho: str) -> None:
        if self.existe(caminho):
            raise JaExiste(caminho)
        destino = self.raiz / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporario = destino.with_name(destino.name + ".parte")
        shutil.copyfile(origem, temporario)
        os.replace(temporario, destino)

    def mesmo_conteudo(self, origem: Path, caminho: str) -> bool:
        return filecmp.cmp(origem, self.raiz / caminho, shallow=False)

    def listar(self) -> list[str]:
        if not self.raiz.is_dir():
            return []
        return sorted(
            p.relative_to(self.raiz).as_posix()
            for p in self.raiz.rglob("*")
            if p.is_file() and not p.name.startswith(".") and not p.name.endswith(".parte")
        )


class Azure:
    """Um contentor de Azure Blob Storage, através da CLI ``az`` com sessão iniciada."""

    def __init__(self, conta: str, contentor: str):
        self.conta = conta
        self.contentor = contentor

    def __str__(self) -> str:
        return f"Azure {self.conta}/{self.contentor}"

    def _az(self, *args: str) -> str:
        comando = [
            "az", "storage", "blob", *args,
            "--account-name", self.conta,
            "--container-name", self.contentor,
            "--auth-mode", "login",
        ]  # fmt: skip
        try:
            r = subprocess.run(comando, capture_output=True, text=True)
        except FileNotFoundError as e:
            raise ErroArmazenamento(
                "a CLI 'az' não está instalada (https://aka.ms/azure-cli)"
            ) from e
        if r.returncode != 0:
            if "BlobAlreadyExists" in r.stderr or "already exists" in r.stderr:
                raise JaExiste(r.stderr.strip())
            raise ErroArmazenamento(r.stderr.strip() or f"az terminou com {r.returncode}")
        return r.stdout

    def existe(self, caminho: str) -> bool:
        saida = self._az("exists", "--name", caminho, "--query", "exists", "-o", "tsv")
        return saida.strip().lower() == "true"

    def mesmo_conteudo(self, origem: Path, caminho: str) -> bool:
        """Compara tamanho e, quando o Azure o guarda, o MD5."""
        saida = self._az(
            "show", "--name", caminho,
            "--query", "[properties.contentLength, properties.contentSettings.contentMd5]",
            "-o", "tsv",
        )  # fmt: skip
        campos = saida.split()
        if not campos or int(campos[0]) != origem.stat().st_size:
            return False
        if len(campos) > 1 and campos[1] not in ("None", ""):
            return _md5_base64(origem) == campos[1]
        return True

    def carregar(self, origem: Path, caminho: str) -> None:
        self._az(
            "upload",
            "--file", str(origem),
            "--name", caminho,
            "--overwrite", "false",
            "--content-type", tipo_conteudo(caminho),
            "--content-cache-control", CACHE,
            # Os leitores embutidos ignoram isto; faz com que abrir o endereço
            # directamente (o link "Descarregar") guarde o ficheiro.
            "--content-disposition", "attachment",
            "--content-md5", _md5_base64(origem),
            "--only-show-errors",
        )  # fmt: skip

    def listar(self) -> list[str]:
        saida = self._az("list", "--num-results", "*", "--query", "[].name", "-o", "tsv")
        return sorted(l for l in saida.splitlines() if l)


VAR_LOCAL = "BIBLIOTECA_ARMAZENAMENTO_LOCAL"


def de_config(config: dict) -> Local | Azure:
    """O armazenamento configurado. A variável de ambiente
    BIBLIOTECA_ARMAZENAMENTO_LOCAL=<pasta> troca-o por uma pasta local,
    para experimentar sem tocar no Azure."""
    if os.environ.get(VAR_LOCAL):
        return Local(os.environ[VAR_LOCAL])
    a = config.get("armazenamento") or {}
    tipo = a.get("tipo")
    if tipo == "local":
        return Local(a["raiz"])
    if tipo == "azure":
        return Azure(a["conta"], a["contentor"])
    raise ErroArmazenamento(
        "catalogo/config.yaml: 'armazenamento.tipo' tem de ser 'azure' ou 'local'"
    )
