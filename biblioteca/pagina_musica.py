"""Arrumação final da página de uma música: tirar as secções vazias e pôr os
atalhos (Cifra, Guias, Partitura…) logo a seguir ao título."""

from __future__ import annotations

import re
from html import escape


def sinalizar_erro(titulo: str) -> str:
    """O rascunho fica no dispositivo até o membro o enviar ao ensaiador."""
    return f"""
<details class="correccao" data-search-exclude data-musica="{escape(titulo, quote=True)}">
  <summary>Sinalizar erro</summary>
  <p>Prepara uma mensagem para o ensaiador rever. A proposta não altera o Cancioneiro.</p>
  <label>Onde encontraste o erro?
    <select>
      <option>Letra ou cifra</option><option>Tom</option><option>Título ou créditos</option>
      <option>Partitura ou guia</option><option>Áudio</option><option>Ligação</option><option>Outro</option>
    </select>
  </label>
  <label>O que deve mudar?
    <textarea rows="3" maxlength="1200" placeholder="Indica a secção, o problema e a correcção proposta."></textarea>
  </label>
  <button type="button" class="md-button" disabled>Copiar mensagem</button>
  <span role="status"></span>
  <label hidden>Selecciona e copia a mensagem para o ensaiador<textarea rows="5" readonly></textarea></label>
</details>

"""

# secções escritas à mão que muitas vezes ficam só com o título
_VAZIAVEIS = ("Recursos", "Letra", "Notas", "Notas do autor")
_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
_SECCAO = re.compile(r"^## (?P<titulo>[^\n{]+?)\s*(?:\{[^}]*\})?\n(?P<corpo>.*?)(?=^## |^<nav class=\"vizinhas\"|^<p class=\"pesquisa-sem-acentos\"|\Z)", re.M | re.S)

# (rótulo da acção, âncora, marca que diz que a secção existe)
_ATALHOS = [
    ("Cifra", "cifra", "## Cifra"),
    ("Tocar", "tocar", "## Partitura interactiva"),
    ("Por instrumento", "por-instrumento", "## Por instrumento"),
    ("Partitura", "partitura", "# Partitura {#partitura}"),
    ("Áudio", "audio", "# Áudio {#audio}"),
    ("Tocámos", "onde-a-tocamos", "## Onde a tocámos"),
]
# um ícone de traço por acção (24×24, a cor vem do texto)
_ICONES = {
    "cifra": '<path d="M5 7h14M5 12h14M5 17h9"/>',
    "tocar": '<path d="M8 5.5v13l10.5-6.5z"/>',
    "por-instrumento": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
    "partitura": '<path d="M9 18V5.5l10-2V16"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="16" r="2.5"/>',
    "audio": '<path d="M4 10v4M8 6.5v11M12 3.5v17M16 7.5v9M20 10.5v3"/>',
    "onde-a-tocamos": '<path d="M12 21s-6.5-5.6-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.4 12 21 12 21z"/><circle cx="12" cy="10.5" r="2.3"/>',
}
_FIM_DA_CAPA = re.compile(r'^<div class="musica-capa__fim"></div>\n', re.M)


def sem_seccoes_vazias(markdown: str) -> str:
    def trocar(m: re.Match) -> str:
        if m.group("titulo").strip() in _VAZIAVEIS and not _COMENTARIO.sub("", m.group("corpo")).strip():
            return ""
        return m.group(0)

    return _SECCAO.sub(trocar, markdown)


def atalhos(markdown: str) -> str:
    """A barra de acções (um ícone e um rótulo por secção), ou '' se a página
    tiver menos de duas secções para saltar."""
    # "## Partitura" (só um tipo de material) ou "### Partitura" (dentro de Material)
    itens = [(t, a) for t, a, marca in _ATALHOS if marca in markdown]
    if len(itens) < 2:
        return ""

    def accao(texto: str, ancora: str) -> str:
        icone = (
            '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_ICONES[ancora]}</svg>'
        )
        return (
            f'<a href="#{ancora}" data-accao="{ancora}">'
            f'<span class="musica-accoes__icone" aria-hidden="true">{icone}</span>{texto}</a>'
        )

    links = "".join(accao(t, a) for t, a in itens)
    return f'<nav class="musica-accoes" aria-label="Nesta página" data-n="{len(itens)}" data-search-exclude>{links}</nav>\n'


def com_atalhos(markdown: str) -> str:
    bloco = atalhos(markdown)
    m = _FIM_DA_CAPA.search(markdown)
    if not bloco or not m:
        return markdown
    return markdown[: m.end()] + "\n" + bloco + markdown[m.end() :]


_LETRA = re.compile(r"^## Letra[^\n]*\n(?P<corpo>.*?)(?=^## |\Z)", re.M | re.S)


def tem_letra(markdown: str, tem_cifra: bool) -> bool:
    """A música tem a letra no manual: na cifra, ou escrita na secção «Letra»."""
    if tem_cifra:
        return True
    m = _LETRA.search(markdown)
    return bool(m and _COMENTARIO.sub("", m.group("corpo")).strip())


def com_letra_em_falta(markdown: str, editar_url: str) -> str:
    """Na secção «Letra» vazia, um aviso com a ligação para a escrever (em vez de a
    secção desaparecer). Sem secção «Letra», ou com letra, nada muda."""
    m = _LETRA.search(markdown)
    if not m or _COMENTARIO.sub("", m.group("corpo")).strip():
        return markdown
    aviso = (
        '<div class="letra-em-falta" data-search-exclude>'
        "<p>Ainda não temos a letra desta música no manual.</p>"
        f'<p><a href="{editar_url}">Escrever a letra</a> (abre a página no GitHub; '
        "a letra vai entre <code>```</code>, por baixo de «Letra»). Se é instrumental, "
        "marca-a com <code>instrumental: true</code> no catálogo.</p></div>"
    )
    return markdown[: m.start("corpo")] + "\n" + aviso + "\n\n" + markdown[m.end("corpo") :]
