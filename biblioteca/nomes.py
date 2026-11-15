"""Normalização de nomes: slugs e nomes de ficheiros no armazenamento."""

from __future__ import annotations

import re
import unicodedata


def slugificar(texto: str) -> str:
    """'Dó Menor Entunado' -> 'do-menor-entunado'."""
    sem_acentos = (
        unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", sem_acentos.lower()).strip("-")
    return slug


def separar_extensao(nome: str) -> tuple[str, str]:
    """'Full Score.PDF' -> ('Full Score', 'pdf'). Sem extensão -> (nome, '')."""
    m = re.match(r"^(.*)\.([A-Za-z0-9]{1,5})$", nome)
    if not m:
        return nome, ""
    return m.group(1), m.group(2).lower()


def nome_blob(nome: str) -> str:
    """'Essenciasung - Sax Tenor 1.pdf' -> 'essenciasung-sax-tenor-1.pdf'."""
    base, ext = separar_extensao(nome)
    slug = slugificar(base) or "ficheiro"
    return f"{slug}.{ext}" if ext else slug
