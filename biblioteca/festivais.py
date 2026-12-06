"""Índice visual dos festivais: as listas de festivais passam a grelha de cartazes.

As páginas de índice (``actuacoes/festivais/index.md`` e ``…/<ano>/index.md``)
continuam a ser escritas à mão, com uma linha por festival:

    #### [XVI Ciclone - Festival Internacional … (2024)](./xvi-ciclone.md)

Na construção do site, cada sequência dessas linhas é trocada por uma grelha
com o cartaz (ou, sem cartaz, o nome sobre a capa preta) e o nome curto. A
ordem é a da lista; quem escreve não precisa de saber nada disto.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Optional

PAGINA_INDICE = re.compile(r"^actuacoes/festivais/(?:\d{4}/)?index\.md$")
_LINHA = re.compile(r"^#{3,4}\s*\[(?P<titulo>[^\]]+)\]\((?P<alvo>[^)\s]+\.md)\)\s*$")
_ANO = re.compile(r"^\s*-\s*\[(?P<ano>\d{4})\]\((?P<alvo>[^)\s]+index\.md)\)\s*$")
_CARTAZ = re.compile(r"\{\{\s*image_poster_dir\s*\}\}/(?P<caminho>[^)\s]+)")


@dataclass
class Festival:
    titulo: str
    curto: str
    ano: str
    url: str
    cartaz: Optional[str]  # caminho relativo a _assets/images/posters


def nome_curto(titulo: str) -> tuple[str, str]:
    """'XVI Ciclone - Festival … (2024)' -> ('XVI Ciclone', '2024')."""
    ano = ""
    m = re.search(r"\((\d{4})\)\s*$", titulo)
    if m:
        ano = m.group(1)
        titulo = titulo[: m.start()].strip()
    partes = re.split(r"\s+[-–—]\s+", titulo)
    curto = partes[0].strip()
    # "XXVI - Festa Ibérica": o número sozinho não chega (como em Festival.curto)
    if len(partes) > 1 and re.fullmatch(r"[IVXLC]+|\d+º?", curto):
        curto = f"{curto} {partes[1].strip()}"
    return curto or titulo, ano


def url_de(alvo: str) -> str:
    """'./xvi-ciclone.md' -> 'xvi-ciclone/'; './2023/index.md' -> '2023/'."""
    alvo = alvo[2:] if alvo.startswith("./") else alvo
    sem = alvo[: -len(".md")]
    if sem == "index" or sem.endswith("/index"):
        sem = sem[: -len("index")]
    else:
        sem += "/"
    return sem


def cartaz_de(ficheiro: Path) -> Optional[str]:
    try:
        texto = ficheiro.read_text(encoding="utf-8")
    except OSError:
        return None
    m = _CARTAZ.search(texto)
    return m.group("caminho") if m else None


def _miniatura(docs: Path, cartaz: str) -> str:
    """Usa a miniatura se existir (tools/miniaturas_cartazes.sh); senão o original."""
    base = posixpath.splitext(cartaz)[0] + ".jpg"
    if (docs / "_assets/images/posters/miniaturas" / base).exists():
        return f"_assets/images/posters/miniaturas/{base}"
    return f"_assets/images/posters/{cartaz}"


def _cartao(f: Festival, docs: Path, raiz: str, detalhes: tuple[str, ...] = (), destaques: tuple[str, ...] = ()) -> str:
    titulo = escape(f.titulo, quote=True)
    if f.cartaz:
        src = escape(f"{raiz}/{_miniatura(docs, f.cartaz)}", quote=True)
        # sem-lightbox: a imagem já está dentro de uma ligação para o festival
        capa = (
            f'<img class="sem-lightbox" src="{src}" alt="" loading="lazy" '
            'decoding="async" width="360" height="508">'
        )
    else:
        # sem cartaz: o ano, grande, sobre a capa preta (o nome já vem por baixo)
        # sem cartaz: o nome do festival no lugar da imagem (em vez de mosaicos iguais)
        capa = f'<span class="cartazes__sem" aria-hidden="true">{escape(f.curto)}</span>'
    ano = f'<span class="cartazes__ano">{escape(f.ano)}</span>' if f.ano else ""
    meta = "".join(f'<span class="cartazes__detalhe">{escape(t)}</span>' for t in detalhes if t)
    classes = "".join(f" cartazes__capa--{nivel}" for nivel in destaques)
    rotulos = {"maior": "Melhor Tuna", "destaque": "Tuna Mais Tuna"}
    premios = " · ".join(rotulos[n] for n in destaques)
    if premios:
        titulo += " — " + premios
    icones = {
        "maior": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v6a5 5 0 0 1-10 0V3Zm0 2H3v3a4 4 0 0 0 4 4m10-7h4v3a4 4 0 0 1-4 4M12 14v5m-4 2h8m-7-2h6"/></svg>',
        "destaque": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z"/></svg>',
    }
    etiquetas = (
        '<span class="cartazes__distincoes">'
        + "".join(f'<span class="cartazes__distincao cartazes__distincao--{n}">{icones[n]}<span>{rotulos[n]}</span></span>' for n in destaques)
        + '</span>'
    ) if destaques else ''
    return (
        f'<li><a href="{escape(f.url, quote=True)}" title="{titulo}">'
        f'<span class="cartazes__capa{classes}">{capa}{etiquetas}</span>'
        f'<span class="cartazes__nome">{escape(f.curto)}</span>{ano}{meta}</a></li>'
    )


def transformar(markdown: str, pagina: str, docs: Path, raiz: str) -> str:
    """Troca as listas de festivais da página por grelhas de cartazes."""
    if not PAGINA_INDICE.match(pagina):
        return markdown
    pasta = posixpath.dirname(pagina)
    linhas = markdown.split("\n")
    saida: list[str] = []
    grupo: list[Festival] = []
    anos: list[tuple[str, str]] = []

    def fechar() -> None:
        if grupo:
            itens = "".join(_cartao(f, docs, raiz) for f in grupo)
            saida.append(f'\n<ul class="cartazes">{itens}</ul>\n')
            grupo.clear()
        if anos:
            ligacoes = "".join(f'<a href="{escape(u, quote=True)}">{a}</a>' for a, u in anos)
            saida.append(f'\n<nav class="anos" aria-label="Festivais por ano">{ligacoes}</nav>\n')
            anos.clear()

    for linha in linhas:
        m = _LINHA.match(linha)
        a = _ANO.match(linha)
        if m:
            if anos:
                fechar()
            curto, ano = nome_curto(m.group("titulo"))
            alvo = m.group("alvo")
            ficheiro = docs / posixpath.normpath(posixpath.join(pasta, alvo))
            grupo.append(
                Festival(
                    titulo=m.group("titulo"),
                    curto=curto,
                    ano=ano,
                    url=url_de(alvo),
                    cartaz=cartaz_de(ficheiro),
                )
            )
        elif a:
            if grupo:
                fechar()
            anos.append((a.group("ano"), url_de(a.group("alvo"))))
        elif linha.strip() == "" and (grupo or anos):
            continue  # linhas em branco entre itens da mesma lista
        else:
            fechar()
            saida.append(linha)
    fechar()
    return "\n".join(saida)


_MESES = ("Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro")


def meses_do_festival(f) -> str:
    """Meses declarados nas datas; em falta, usa noites do ano desta edição."""
    datas = str(f.dados.get("datas") or "")
    meses = re.findall(r"\b(" + "|".join(_MESES) + r")\b", datas, re.I)
    if meses:
        return "–".join(dict.fromkeys(m.capitalize() for m in meses))
    datas_iso = re.findall(r"\b" + re.escape(f.ano) + r"-(\d{2})-\d{2}\b", datas)
    if not datas_iso:
        datas_iso = [str(n.get("data", ""))[5:7] for n in f.noites
                     if str(n.get("data", "")).startswith(f.ano + "-")]
    return "–".join(_MESES[m - 1] for m in sorted({int(m) for m in datas_iso if m.isdigit() and 1 <= int(m) <= 12}))


def data_do_festival(f) -> str:
    """Ordena pela data da edição, sem usar datas copiadas de outros anos."""
    from datetime import date

    texto = str(f.dados.get("datas") or "")
    anos = re.findall(r"\b(?:19|20)\d{2}\b", texto)
    if not anos or f.ano in anos:
        mes = re.search(r"\b(" + "|".join(_MESES) + r")\b", texto, re.I)
        if mes:
            numero = _MESES.index(mes.group().capitalize()) + 1
            dia = re.search(r"\b(\d{1,2})\b", texto[:mes.start()])
            try:
                return date(int(f.ano), numero, int(dia.group()) if dia else 1).isoformat()
            except ValueError:
                pass
        iso = re.search(re.escape(f.ano) + r"-\d{2}-\d{2}", texto)
        if iso:
            try:
                return date.fromisoformat(iso.group()).isoformat()
            except ValueError:
                pass
    datas = []
    for noite in f.noites:
        try:
            d = date.fromisoformat(str(noite.get("data", "")))
            if str(d.year) == f.ano:
                datas.append(d.isoformat())
        except ValueError:
            pass
    return min(datas, default="")


def destaques_do_festival(f) -> tuple[str, ...]:
    from .festivais_dados import nivel_premio

    niveis = {nivel_premio(p) for p in (f.premios or [])}
    # Distinções visuais não alteram as categorias nem os totais do palmarés.
    niveis.update(nivel_premio(p) for p in f.dados.get("destaques_cartaz", []))
    return tuple(n for n in ("maior", "destaque") if n in niveis)


def por_ano(festivais, docs: Path, raiz: str) -> str:
    """Todos os festivais, por ano, com âncoras e pesquisa na mesma grelha."""
    from .navegacao import sem_acentos

    grupos: dict[str, list] = {}
    for festival in festivais:
        grupos.setdefault(festival.ano, []).append(festival)
    seccoes = []
    for ano in sorted(grupos, reverse=True):
        itens = []
        for f in sorted(grupos[ano], key=lambda f: (data_do_festival(f), f.slug), reverse=True):
            mes = meses_do_festival(f)
            cidade = str(f.dados.get("cidade") or "")
            organizadora = str(f.dados.get("organizadora") or "")
            detalhes = (" · ".join(t for t in [mes, cidade] if t), organizadora, "Extra-concurso" if f.participacao == "extra-concurso" else "")
            cartao = _cartao(Festival(f.nome, f.curto, "", f"{raiz}/{url_de(f.pagina)}",
                                     cartaz_de(docs / f.pagina)), docs, raiz, detalhes, destaques_do_festival(f))
            procura = sem_acentos(" ".join([f.nome, f.ano, mes, cidade, organizadora, f.participacao_nome, *(f.premios or [])]))
            itens.append(cartao.replace("<li>", f'<li data-procura="{escape(procura, quote=True)}" data-participacao="{f.participacao}"{" hidden" if f.participacao == "extra-concurso" else ""}>', 1))
        n = sum(f.participacao == "a-concurso" for f in grupos[ano])
        seccoes.append(
            f'<section class="festivais-anos__seccao" id="ano-{ano}"{" hidden" if not n else ""}><h2>{ano} '
            f'<small>{n} {"festival" if n == 1 else "festivais"}</small></h2>'
            f'<ul class="cartazes">{"".join(itens)}</ul></section>'
        )
    nav = '<nav class="festivais-anos__nav" aria-label="Ir para o ano">' + "".join(
        f'<a href="#ano-{ano}" aria-label="Ir para {ano}" title="{ano}"'
        + (' hidden' if all(f.participacao == "extra-concurso" for f in grupos[ano]) else '')
        + (' class="festivais-anos__marco"' if ano == max(grupos) or int(ano) % 10 == 0 else '')
        + '>'
        + (ano if ano == max(grupos) or int(ano) % 10 == 0 else '<span aria-hidden="true"></span>')
        + '</a>' for ano in sorted(grupos, reverse=True)
    ) + '</nav>'
    return (
        '<div class="festivais-anos">'
        '<p class="festivais-anos__legenda"><span class="festivais-anos__legenda-maior">Melhor Tuna</span>'
        '<span class="festivais-anos__legenda-destaque">Tuna Mais Tuna</span></p>'
        '<label class="festivais-anos__procura">Procurar festivais'
        '<input type="search" placeholder="Nome, ano, mês, cidade, tuna ou prémio" autocomplete="off"></label>'
        '<div class="festivais-anos__participacao" role="group" aria-label="Filtrar por participação">'
        '<button type="button" data-participacao="" aria-pressed="false">Todos</button>'
        '<button type="button" data-participacao="a-concurso" aria-pressed="true">A concurso</button>'
        '<button type="button" data-participacao="extra-concurso" aria-pressed="false">Extra-concurso</button></div>'
        '<p class="festivais-anos__resultado" role="status" aria-live="polite"></p>'
        f'<div class="festivais-anos__corpo"><div>{"".join(seccoes)}</div>{nav}</div>'
        '<p class="festivais-anos__vazio" hidden>Nenhum festival encontrado. Experimenta outra pesquisa.</p></div>'
    )


def navegacao_festivais(atual, festivais, docs: Path, raiz: str) -> str:
    """Edições adjacentes por data, com cartazes, sem voltar ao índice."""
    ordem = sorted(festivais, key=lambda f: (f.ano, data_do_festival(f), f.slug))
    i = next((i for i, f in enumerate(ordem) if f.pagina == atual.pagina), None)
    if i is None:
        return ""
    partes = []
    for lado, f, rotulo in (
        ("anterior", ordem[i - 1] if i > 0 else None, "← Festival anterior"),
        ("seguinte", ordem[i + 1] if i + 1 < len(ordem) else None, "Festival seguinte →"),
    ):
        if f is None:
            continue
        cartaz = cartaz_de(docs / f.pagina)
        if cartaz:
            src = escape(f"{raiz}/{_miniatura(docs, cartaz)}", quote=True)
            capa = f'<img class="sem-lightbox" src="{src}" alt="" width="90" height="127" loading="lazy" decoding="async">'
        else:
            capa = f'<span class="festival-vizinhos__sem" aria-hidden="true">{escape(f.ano)}</span>'
        meta = " · ".join(t for t in (meses_do_festival(f), f.ano, str(f.dados.get("cidade") or "")) if t)
        partes.append(
            f'<a class="festival-vizinhos__{lado}" href="{escape(f"{raiz}/{url_de(f.pagina)}", quote=True)}">'
            f'{capa}<span class="festival-vizinhos__texto"><small>{rotulo}</small>'
            f'<strong>{escape(f.curto)}</strong><span>{escape(meta)}</span></span></a>'
        )
    if not partes:
        return ""
    return '\n\n<nav class="festival-vizinhos" aria-label="Navegar entre festivais" data-search-exclude>' + "".join(partes) + '</nav>\n'
