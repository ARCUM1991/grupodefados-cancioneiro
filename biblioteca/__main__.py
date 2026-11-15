"""Linha de comandos da biblioteca de material.

    python -m biblioteca validar
    python -m biblioteca inventario [--escrever]
    python -m biblioteca ingerir <slug> [CAMINHO_NA_DRIVE ...] [--local PASTA --como PREFIXO] [--sim]
    python -m biblioteca verificar
    python -m biblioteca enviar <pasta>
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import yaml

from . import armazenamento, catalogo, drive, ingestao, inventario
from .nomes import slugificar

RAIZ_CATALOGO = Path("catalogo")
RAIZ_DOCS = Path("docs")


def _carregar() -> catalogo.Catalogo:
    cat = catalogo.carregar(RAIZ_CATALOGO)
    erros = catalogo.validar(cat)
    if erros:
        print("Catálogo inválido:", file=sys.stderr)
        for e in erros:
            print(f"  - {e}", file=sys.stderr)
        raise SystemExit(1)
    return cat


def _raiz_drive(cat: catalogo.Catalogo) -> str:
    raiz = cat.config.get("drive_raiz")
    if not raiz:
        raise SystemExit("catalogo/config.yaml: falta 'drive_raiz' (link da pasta da Drive)")
    return raiz


def _resolver(raiz: str, caminho: str) -> drive.Entrada:
    """Encontra a pasta 'GUIAS/Bandolim/Essência' a partir da raiz da Drive."""
    actual = raiz
    entrada = None
    for parte in [p for p in caminho.split("/") if p]:
        entradas = drive.listar(actual)
        entrada = next((e for e in entradas if e.nome == parte), None)
        if entrada is None:
            raise SystemExit(f"'{parte}' não existe na Drive (em '{caminho}')")
        actual = entrada.url
    if entrada is None:
        raise SystemExit("caminho da Drive vazio")
    return entrada


# ------------------------------------------------------------------- comandos


def cmd_validar(args) -> int:
    cat = _carregar()
    n = sum(len(m.ficheiros) for m in cat.musicas.values())
    print(f"Catálogo válido: {len(cat.musicas)} músicas, {n} ficheiros.")
    return 0


def cmd_inventario(args) -> int:
    cat = _carregar()
    raiz = _raiz_drive(cat)
    topo = {e.nome: e for e in drive.listar(raiz)}
    caminhos: list[str] = []

    for pasta in ("Partituras", "Pautas"):
        if pasta in topo:
            caminhos += [f"{pasta}/{e.nome}" for e in drive.listar(topo[pasta].url) if e.tipo == "pasta"]
    if "GUIAS" in topo:
        for e in drive.listar(topo["GUIAS"].url):
            if e.tipo != "pasta":
                continue
            if slugificar(e.nome) in cat.instrumentos:
                print(f"  a ler GUIAS/{e.nome} …", file=sys.stderr)
                caminhos += [
                    f"GUIAS/{e.nome}/{f.nome}" for f in drive.listar(e.url) if f.tipo == "pasta"
                ]
            else:
                caminhos.append(f"GUIAS/{e.nome}")

    equivalencias = {}
    ficheiro_eq = RAIZ_CATALOGO / "equivalencias.yaml"
    if ficheiro_eq.exists():
        equivalencias = yaml.safe_load(ficheiro_eq.read_text(encoding="utf-8")) or {}

    alteradas = inventario.construir(caminhos, cat.musicas, cat.instrumentos, equivalencias)
    for m in alteradas:
        novo = "" if m.slug in cat.origem_ficheiros else " (nova)"
        print(f"{m.slug}{novo}: {m.titulo} — {len(m.drive)} pastas")
        if m.nomes_alternativos:
            print(f"    também: {', '.join(m.nomes_alternativos)}")
        if args.escrever:
            catalogo.guardar_musica(RAIZ_CATALOGO, m)
    print(
        f"\n{len(alteradas)} músicas {'escritas' if args.escrever else 'por escrever (use --escrever)'}."
    )
    return 0


def cmd_ingerir(args) -> int:
    cat = _carregar()
    slug = args.slug
    if not catalogo.slug_valido(slug):
        raise SystemExit(
            f"'{slug}' não é um slug válido (só minúsculas, dígitos e hífens, ex.: 'geres-tonico')"
        )
    musica = cat.musicas.get(slug)
    if musica is None and not args.titulo:
        raise SystemExit(f"'{slug}' não está no catálogo; para a criar indique --titulo")

    caminhos = list(args.caminhos)
    if not caminhos and not args.local and musica:
        caminhos = list(musica.drive)
    if not caminhos and not args.local:
        raise SystemExit("nada para ingerir: indique caminhos da Drive ou --local")
    if args.local and not args.como:
        raise SystemExit("--local precisa de --como (ex.: --como 'GUIAS/Bandolim/Essência')")

    with tempfile.TemporaryDirectory(prefix="biblioteca-") as tmp:
        tmp = Path(tmp)
        ficheiros: list[tuple[Path, str]] = []
        if caminhos:
            raiz = _raiz_drive(cat)
            for i, caminho in enumerate(caminhos):
                pasta = _resolver(raiz, caminho)
                for relativo, entrada in drive.ficheiros_recursivos(pasta.url):
                    origem = f"{caminho.rstrip('/')}/{relativo}"
                    if entrada.tipo == "gdoc":
                        origem += ".pdf"
                    print(f"  a descarregar {origem} …", file=sys.stderr)
                    # O nome no disco é nosso; o da Drive (que não controlamos)
                    # fica só em `origem`, e nunca é usado como caminho.
                    local = tmp / str(i) / f"{len(ficheiros):05d}"
                    ficheiros.append((drive.descarregar(entrada, local), origem))
        if args.local:
            base = Path(args.local)
            for p in sorted(base.rglob("*")):
                if p.is_file() and not p.name.startswith("."):
                    ficheiros.append((p, f"{args.como.rstrip('/')}/{p.relative_to(base).as_posix()}"))

        propostas = ingestao.propor(slug, ficheiros, cat)
        print(f"\nProposta para '{slug}':\n{ingestao.tabela(propostas)}\n")
        a_carregar = [p for p in propostas if not p.ignorar]
        if not a_carregar:
            print("Nada de novo para carregar.")
            if caminhos and musica:
                # pastas vazias ou só com repetidos: dar como tratadas
                antes = len(musica.drive)
                ingestao.aplicar([], slug, cat, None, RAIZ_CATALOGO, RAIZ_DOCS, pastas=caminhos)
                if len(musica.drive) != antes:
                    print(f"{antes - len(musica.drive)} pastas dadas como tratadas.")
            return 0

        armazem = armazenamento.de_config(cat.config)
        if not args.sim:
            resposta = input(f"Carregar {len(a_carregar)} ficheiros para {armazem}? [s/N] ")
            if resposta.strip().lower() not in ("s", "sim"):
                print("Cancelado. Nada foi alterado.")
                return 1
        m = ingestao.aplicar(
            propostas, slug, cat, armazem, RAIZ_CATALOGO, RAIZ_DOCS,
            titulo=args.titulo, pastas=caminhos,
        )  # fmt: skip
    print(
        f"Feito: {len(a_carregar)} ficheiros carregados. "
        f"Reveja catalogo/musicas/{slug}.yaml e docs/{m.pagina}, e abra um PR."
    )
    return 0


def cmd_verificar(args) -> int:
    cat = _carregar()
    armazem = armazenamento.de_config(cat.config)
    no_catalogo = {f.caminho for m in cat.musicas.values() for f in m.ficheiros} | {
        f.caminho for c in cat.colecoes.values() for f in c.ficheiros
    }
    no_armazem = set(armazem.listar())
    em_falta = sorted(no_catalogo - no_armazem)
    a_mais = sorted(no_armazem - no_catalogo)
    for c in em_falta:
        print(f"EM FALTA no armazenamento: {c}")
    for c in a_mais:
        print(f"DESCONHECIDO do catálogo:  {c}")
    print(
        f"{len(no_catalogo)} no catálogo, {len(no_armazem)} em {armazem}: "
        f"{len(em_falta)} em falta, {len(a_mais)} desconhecidos."
    )
    return 1 if em_falta or a_mais else 0


def cmd_enviar(args) -> int:
    """Carrega para o armazenamento o que o catálogo refere e lá falta, a partir de uma pasta."""
    cat = _carregar()
    origem = armazenamento.Local(args.pasta)
    destino = armazenamento.de_config(cat.config)
    no_catalogo = sorted(
        {f.caminho for m in cat.musicas.values() for f in m.ficheiros}
        | {f.caminho for c in cat.colecoes.values() for f in c.ficheiros}
    )
    ja_la = set(destino.listar())
    enviados = em_falta = 0
    for caminho in no_catalogo:
        if caminho in ja_la:
            continue
        if not origem.existe(caminho):
            print(f"EM FALTA em {args.pasta}: {caminho}")
            em_falta += 1
            continue
        print(f"  a enviar {caminho} …", file=sys.stderr)
        destino.carregar(origem.raiz / caminho, caminho)
        enviados += 1
    print(f"{enviados} enviados para {destino}; {em_falta} em falta; {len(ja_la & set(no_catalogo))} já lá estavam.")
    return 1 if em_falta else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m biblioteca", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("validar", help="valida o catálogo (sem rede)").set_defaults(f=cmd_validar)

    p = sub.add_parser("inventario", help="cria entradas mínimas a partir da Drive")
    p.add_argument("--escrever", action="store_true", help="grava em catalogo/musicas/")
    p.set_defaults(f=cmd_inventario)

    p = sub.add_parser("ingerir", help="carrega o material de uma música")
    p.add_argument("slug")
    p.add_argument(
        "caminhos",
        nargs="*",
        help="pastas na Drive, ex.: 'Partituras/Essência'. Sem nenhuma, usa as de 'drive:' no catálogo",
    )
    p.add_argument("--local", help="pasta no disco com ficheiros já descarregados")
    p.add_argument("--como", help="caminho de origem equivalente na Drive, para --local")
    p.add_argument("--titulo", help="título, se a música ainda não existir no catálogo")
    p.add_argument("--sim", action="store_true", help="não pedir confirmação")
    p.set_defaults(f=cmd_ingerir)

    p = sub.add_parser("enviar", help="envia de uma pasta local o que falta no armazenamento")
    p.add_argument("pasta", help="pasta com a mesma estrutura do armazenamento")
    p.set_defaults(f=cmd_enviar)

    sub.add_parser("verificar", help="compara o catálogo com o armazenamento").set_defaults(
        f=cmd_verificar
    )

    args = parser.parse_args(argv)
    try:
        return args.f(args)
    except (catalogo.ErroCatalogo, drive.ErroDrive, armazenamento.ErroArmazenamento) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
