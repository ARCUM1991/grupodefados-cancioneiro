"""Cifras a partir do Cancioneiro da Tuna (Google Docs).

No Cancioneiro, os acordes estão numa linha por cima da letra, alinhados com
espaços numa letra proporcional. Aqui passam para o formato do manual
(``[Am]letra``), na sílaba aproximada, e as grafias são acertadas para o que o
markdown-it-chords reconhece.

Por omissão todas as músicas ficam com a letra completa, como no Cancioneiro
(``letra_completa: todas`` em ``catalogo/cancioneiro.yaml``). Com uma lista em
``letra_completa``, só essas a levam; as restantes ficam só com os acordes.

Cada cifra gerada tem ``MARCA`` logo a seguir ao título. Uma cifra sem essa linha (escrita ou
corrigida à mão) nunca é substituída.

Uso:
    python -m biblioteca.cancioneiro              # descarrega o documento
    python -m biblioteca.cancioneiro --ficheiro cancioneiro.txt
    python -m biblioteca.cancioneiro --ver        # só mostra o que faria
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import yaml

MARCA = (
    "<!-- Gerada a partir do Cancioneiro (python -m biblioteca.cancioneiro). "
    "Se corrigires esta cifra à mão, apaga esta linha para não ser substituída. -->"
)
EXPORTAR = "https://docs.google.com/document/d/{id}/export?format=txt"

ACORDE = re.compile(
    r"^\(?[A-G](?:#|b|♯|♭)?(?:maj|min|m|M|dim|aug|sus|add|º|°|\+)?[0-9]*"
    r"(?:\([^)]*\))?(?:[0-9+#b-]|M|sus|add|dim|maj)*(?:/[A-G](?:#|b)?)?\)?\*?$"
)
SECCAO = re.compile(
    r"^\[?\(?(INTRO|INSTRUMENTAL|REFR[ÃA]O|CORO|SOLISTA|SOLO|PONTE|FINAL|ESTROFE|"
    r"PRÉ-REFRÃO|PRE-REFRÃO|BAIXOS|TODOS|1ª VOZ|2ª VOZ|PASSACALLE|FIM)[^a-z]*$",
    re.I,
)
_INDICE = re.compile(r"^(?P<titulo>\S.*?)\s{2,}\d+$")
# Os espaços do documento são mais largos do que no modelo de larguras abaixo:
# medido nas ~950 linhas do Cancioneiro, o último acorde cai em média 1,04×
# depois do fim da letra, quando devia cair perto dos 0,85.
_ESCALA = 0.8
# Músicas que no Cancioneiro só têm a letra (sem acordes) e ainda não têm cifra:
# a letra vai para a secção "## Letra" da página, depois desta linha.
MARCA_LETRA = (
    "<!-- Letra do Cancioneiro (python -m biblioteca.cancioneiro). "
    "Se a corrigires à mão, apaga esta linha para não ser substituída. -->"
)
_SECCAO_LETRA = re.compile(r"(^## Letra[ \t]*\n)(.*?)(?=^## |\Z)", re.M | re.S)
NOTA_SO_ACORDES = (
    '!!! info "Só acordes"\n'
    "    A letra desta música não é da Tuna, por isso aqui ficam só os acordes, "
    "linha a linha e por secção. A letra completa está no Cancioneiro da Tuna.\n\n"
)


# ------------------------------------------------------------------ acordes


def largura(c: str, negrito: bool = False) -> float:
    """Largura aproximada (em) de um carácter em Arial."""
    if c == " ":
        return 0.278
    if c in "iljíì.,;:'’|!":
        w = 0.25
    elif c in "fIrt()-[]/":
        w = 0.36
    elif c in "mwMW":
        w = 0.85
    elif c.isupper():
        w = 0.68
    elif c.isdigit():
        w = 0.556
    else:
        w = 0.53
    return w * (1.06 if negrito else 1.0)


def normalizar_acorde(a: str) -> str:
    """Grafia do Cancioneiro -> grafia que o markdown-it-chords reconhece."""
    a = a.strip("*")
    if a.startswith("(") and a.endswith(")") and a.count("(") == 1:
        a = a[1:-1]
    elif a.startswith("(") and ")" not in a:
        a = a[1:]
    elif a.endswith(")") and "(" not in a:
        a = a[:-1]
    a = re.sub(r"7M\b", "maj7", a).replace("º", "°")
    a = re.sub(r"^([A-G][#b]?)\(([A-G][#b]?)\)$", r"\1/\2", a)  # G(D) -> G/D
    a = a.replace("dim6+", "dim6")
    return a.replace("7+", "maj7").replace("5+", "(#5)")  # notação portuguesa


def tokens_acorde(linha: str) -> list[tuple[int, str]] | None:
    """[(coluna, acorde)] se a linha só tiver acordes; senão None."""
    s = linha.replace(" ", " ")
    out = []
    for m in re.finditer(r"\S+", s):
        limpo = m.group().strip(",;")
        limpo = re.sub(r"/\(([A-G][#b]?)\)$", r"/\1", limpo)  # A7/(Bb) -> A7/Bb
        if ACORDE.match(limpo):
            out.append((m.start(), normalizar_acorde(limpo)))
        elif re.fullmatch(r"[-–—|x0-9()]+", limpo, re.I):
            continue  # tempos, repetições
        else:
            return None
    return out or None


def _posicao(linha_acordes: str, col: int, letra: str) -> int:
    alvo = _ESCALA * sum(largura(c, True) for c in linha_acordes[:col])
    acc = 0.0
    for i, c in enumerate(letra):
        w = largura(c)
        if acc + w / 2 > alvo:
            return i
        acc += w
    return len(letra)


def _ajustar(letra: str, pos: int) -> int:
    """No espaço passa à palavra seguinte; nas 2 primeiras letras, ao início da palavra."""
    if pos >= len(letra):
        return len(letra)
    if letra[pos] == " ":
        return pos + 1
    i = pos
    while i > 0 and letra[i - 1] != " " and pos - i < 2:
        i -= 1
    return i if i == 0 or letra[i - 1] == " " else pos


def juntar(linha_acordes: str, acordes: list[tuple[int, str]], letra: str) -> str:
    """Põe os acordes de uma linha dentro da letra que está por baixo."""
    letra = letra.rstrip()
    sitios = [(_ajustar(letra, _posicao(linha_acordes, col, letra)), ac) for col, ac in acordes]
    out, extra = letra, ""
    for p, ac in sorted(sitios, key=lambda x: x[0], reverse=True):
        if p >= len(letra):
            extra = f" [{ac}]" + extra
        else:
            out = out[:p] + f"[{ac}]" + out[p:]
    return out + extra


def _tempos(acordes: list[tuple[int, str]]) -> str:
    return " ".join(f"[{a}]" for _, a in acordes)


# ------------------------------------------------------------------- cifra


def cifra(titulo: str, linhas: list[str], completa: bool) -> str:
    """Markdown da cifra de uma música (sem a MARCA)."""
    out: list[str] = []

    def par(texto: str) -> None:
        out.extend([texto, ""])

    i, estrofe = 0, False
    while i < len(linhas):
        l = linhas[i].replace(" ", " ").rstrip()
        if not l.strip():
            # vazia = mudança de estrofe; só com espaços = linha de acordes vazia
            estrofe = estrofe or linhas[i] == ""
            i += 1
            continue
        if estrofe and out and out[-2:] != ["<br>", ""]:
            par("<br>")
        estrofe = False

        partes = l.strip().split(None, 1)  # "INSTRUMENTAL Am E7 ..."
        m = re.match(r"^\s*(\[?[A-ZÀ-Ú0-9ª ()\-]{3,}\]?(?:\s*x\d)?)\s{2,}(.*)$", l)
        if len(partes) == 2 and SECCAO.match(partes[0]) and tokens_acorde(partes[1]):
            par(partes[0].strip("[]").upper())
            par(_tempos(tokens_acorde(partes[1])))
        elif m and SECCAO.match(m.group(1).strip()) and tokens_acorde(m.group(2)):
            par(m.group(1).strip("[] ").upper())
            par(_tempos(tokens_acorde(m.group(2))))
        elif SECCAO.match(l.strip()):
            par(l.strip().strip("[]").upper())
        elif ac := tokens_acorde(l):
            seguinte = linhas[i + 1] if i + 1 < len(linhas) else ""
            if seguinte.strip() and not tokens_acorde(seguinte) and not SECCAO.match(seguinte.strip()):
                letra = seguinte.replace(" ", " ").strip()
                par(juntar(l, ac, letra) if completa else _tempos(ac))
                i += 1
            else:
                par(_tempos(ac))
        elif completa:
            par(l.strip())
        i += 1

    texto = "\n".join(out).strip()
    texto = re.sub(r"(<br>\n\n)+", "<br>\n\n", texto)
    texto = re.sub(r"\]\(", r"]\\(", texto)  # "[F](tu…)" seria uma ligação
    texto = re.sub(r"^(<br>\n\n)+|(\n\n<br>)+$", "", texto)
    nota = "" if completa else NOTA_SO_ACORDES
    return f'# {titulo} - Cifra\n\n{nota}<div class="chords">\n\n{texto}\n\n</div>\n'


def letra(linhas: list[str]) -> str:
    """A letra tal como está no Cancioneiro, num bloco, com as estrofes separadas."""
    out: list[str] = []
    for l in linhas:
        s = l.replace(" ", " ").strip()
        if s:
            out.append(s)
        elif out and out[-1]:
            out.append("")
    texto = "\n".join(out).strip().replace("```", "'''")
    return f"```\n{texto}\n```"


def com_letra(pagina: str, bloco: str) -> str | None:
    """A página com a letra na secção "## Letra"; None se a secção já tem uma letra
    escrita à mão (ou não existe)."""
    m = _SECCAO_LETRA.search(pagina)
    if not m:
        return None
    resto = re.sub(r"<!--.*?-->", "", m.group(2), flags=re.S).strip()
    if resto and MARCA_LETRA not in m.group(2):
        return None
    modelo = re.search(r"<!-- Letra da música\..*?-->\n", m.group(2))
    novo = f"\n{modelo.group(0) if modelo else ''}{MARCA_LETRA}\n\n{bloco}\n\n"
    return pagina[: m.start(2)] + novo + pagina[m.end(2) :]


# --------------------------------------------------------------- documento


def _slug(texto: str) -> str:
    s = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def indice(linhas: list[str]) -> tuple[list[str], int]:
    """Títulos do índice ('A Fonte e o teu nome        3') e a linha onde o índice acaba.

    O índice acaba quando aparece, sozinho, o primeiro título: é o início do corpo.
    """
    titulos: list[str] = []
    fim = -1
    for i, l in enumerate(linhas):
        s = l.strip()
        if titulos and s == titulos[0]:
            break
        m = _INDICE.match(s)
        if m:
            titulos.append(m.group("titulo"))
            fim = i
    return titulos, fim


def separar(linhas: list[str], variantes: dict[str, str]) -> dict[str, list[str]]:
    """{título do índice: linhas da música}. Procura os títulos pela ordem do índice,
    para um título que também aparece na letra ('Fim') não cortar a música."""
    titulos, fim_indice = indice(linhas)
    pos, marcas = fim_indice + 1, []
    for t in titulos:
        alvo = variantes.get(t, t)
        j = next((i for i in range(pos, len(linhas)) if linhas[i].strip() == alvo), None)
        if j is not None:
            marcas.append((j, t))
            pos = j + 1
    return {
        t: linhas[i + 1 : (marcas[k + 1][0] if k + 1 < len(marcas) else len(linhas))]
        for k, (i, t) in enumerate(marcas)
    }


@dataclass
class Relatorio:
    escritas: list[str] = field(default_factory=list)
    protegidas: list[str] = field(default_factory=list)  # sem MARCA: não se toca
    sem_acordes: list[str] = field(default_factory=list)
    letras: list[str] = field(default_factory=list)  # só letra: na secção "## Letra"
    sem_pagina: list[str] = field(default_factory=list)  # títulos sem música no manual


def gerar(texto: str, config: dict, docs: Path, escrever: bool = True) -> Relatorio:
    linhas = texto.splitlines()
    musicas = config.get("musicas") or {}
    escolha = config.get("letra_completa", "todas")
    todas = escolha == "todas"
    completas = set() if todas else set(escolha or [])
    rel = Relatorio()
    for titulo, corpo in separar(linhas, config.get("variantes") or {}).items():
        slug = musicas.get(titulo) or _slug(titulo)
        pagina = docs / "musicas" / slug / "index.md"
        if not pagina.exists():
            rel.sem_pagina.append(titulo)
            continue
        if not any(tokens_acorde(l) for l in corpo):
            # Só letra: vai para a página, se a música ainda não tem cifra (que a traria).
            texto_pagina = pagina.read_text(encoding="utf-8")
            nova = None
            if (todas or slug in completas) and any(l.strip() for l in corpo):
                if not pagina.with_name("cifra.md").exists():
                    nova = com_letra(texto_pagina, letra(corpo))
            if nova is None:
                rel.sem_acordes.append(slug)
                continue
            if escrever and nova != texto_pagina:
                pagina.write_text(nova, encoding="utf-8")
            rel.letras.append(slug)
            continue
        destino = pagina.with_name("cifra.md")
        if destino.exists() and MARCA not in destino.read_text(encoding="utf-8"):
            rel.protegidas.append(slug)
            continue
        nome = pagina.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        titulo_md, resto = cifra(nome, corpo, todas or slug in completas).split("\n", 1)
        md = f"{titulo_md}\n{MARCA}\n{resto}"  # o título tem de ser a 1.ª linha
        if escrever:
            destino.write_text(md, encoding="utf-8")
        rel.escritas.append(slug)
    return rel


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ficheiro", help="export .txt do Cancioneiro (por omissão, descarrega-o)")
    p.add_argument("--config", default="catalogo/cancioneiro.yaml")
    p.add_argument("--docs", default="docs")
    p.add_argument("--ver", action="store_true", help="não escreve nada; só mostra o que faria")
    a = p.parse_args(argv)

    config = yaml.safe_load(Path(a.config).read_text(encoding="utf-8")) or {}
    if a.ficheiro:
        texto = Path(a.ficheiro).read_text(encoding="utf-8")
    else:
        url = EXPORTAR.format(id=config["documento"])
        with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (endereço fixo)
            texto = r.read().decode("utf-8")

    rel = gerar(texto, config, Path(a.docs), escrever=not a.ver)
    print(f"{'Escreveria' if a.ver else 'Escritas'}: {len(rel.escritas)} cifras")
    if rel.protegidas:
        print("Não tocadas (sem a linha de marca, corrigidas à mão):", ", ".join(rel.protegidas))
    if rel.letras:
        print(f"{'Poria' if a.ver else 'Posta'} a letra (sem acordes no Cancioneiro):", ", ".join(rel.letras))
    if rel.sem_acordes:
        print("Sem acordes no Cancioneiro:", ", ".join(rel.sem_acordes))
    if rel.sem_pagina:
        print("No Cancioneiro mas sem página no manual:", ", ".join(rel.sem_pagina))
    return 0


if __name__ == "__main__":
    sys.exit(main())
