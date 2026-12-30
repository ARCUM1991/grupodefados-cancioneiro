import pytest

from biblioteca import discografia as d

YAML = (
    "albuns:\n"
    "  - {titulo: Por Sair, estado: producao}\n"
    "  - {titulo: Velho, ano: 2000, formato: K7, curto: O Velho, spotify: AAAAAAAAAAAA, faixas: ["
    "{titulo: Sonho, spotify: BBBBBBBBBBBB, duracao: '2:51', slug: sonho}]}\n"
    "  - {titulo: Novo, ano: 2014, formato: CD, capa: discografia/novo.webp, ficha: {Estúdio: Alguém, Textos: Outro},"
    " spotify: CCCCCCCCCCCC, faixas: ["
    "{titulo: Sonho, spotify: DDDDDDDDDDDD, duracao: '61:30', bpm: 160, slug: sonho},"
    " {titulo: 'Fim <2>', spotify: EEEEEEEEEEEE, duracao: '0:45', slug: fim},"
    " {titulo: Outra, spotify: FFFFFFFFFFFF}]}\n"
)
INFO = {"sonho": ("arranjo", "Em"), "fim": ("", "")}


@pytest.fixture
def albuns(tmp_path):
    f = tmp_path / "d.yaml"
    f.write_text(YAML, encoding="utf-8")
    return d.carregar(f)


def test_carregar_em_producao_primeiro_e_bpm(albuns):
    assert [a.titulo for a in albuns] == ["Por Sair", "Novo", "Velho"]
    assert [a.em_producao for a in albuns] == [True, False, False]
    assert albuns[0].ano == 0 and albuns[0].spotify == "" and albuns[0].faixas == []
    assert [f.bpm for f in albuns[1].faixas] == ["160", "", ""]
    assert albuns[2].curto == "O Velho"


def test_album_lancado_precisa_de_ano_e_spotify(tmp_path):
    f = tmp_path / "d.yaml"
    f.write_text("albuns:\n  - {titulo: X, ano: 2000}\n", encoding="utf-8")
    with pytest.raises((ValueError, KeyError)):
        d.carregar(f)
    f.write_text("albuns:\n  - {titulo: X, ano: 2000, spotify: AAAAAAAAAAAA, faixas: [{titulo: A, spotify: BBBBBBBBBBBB, bpm: rápido}]}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="bpm"):
        d.carregar(f)


def test_duracao_total():
    F = d.Faixa
    assert d.duracao_total([F("a", "x", "2:51"), F("b", "x", "0:45")]) == "4 min"
    assert d.duracao_total([F("a", "x", "61:30"), F("b", "x", "52:10")]) == "1 h 54 min"
    assert d.duracao_total([F("a", "x", "60:00")]) == "1 h"
    assert d.duracao_total([F("a", "x")]) == ""


def test_faixa_vermelha_numeros_e_indice(albuns):
    html = d.pagina(albuns, "/r", INFO)
    assert html.count("<h1") == 1
    assert '<p class="disco__sobre">O que a Tuna gravou</p><h1 class="disco__titulo">Discografia</h1>' in html
    # só conta o que já saiu
    assert "<dt>Álbuns</dt><dd>2</dd>" in html and "<dt>Faixas</dt><dd>4</dd>" in html and "<dt>Anos</dt><dd>2000–2014</dd>" in html
    indice = html.split('<nav class="disco__indice" aria-label="Álbuns">')[1].split("</nav>")[0]
    assert indice.index('href="#por-sair"') < indice.index('href="#novo-2014"') < indice.index('href="#velho-2000"')
    assert '<img class="sem-lightbox" src="/r/_assets/images/discografia/novo.webp" alt="" width="192" height="192">' in indice
    assert "O Velho" in indice and "Em produção" in indice
    assert indice.count("disco__indice-vazio") == 2          # o que está por sair e o álbum sem capa


def test_album_lancado(albuns):
    html = d.pagina(albuns, "/r", INFO)
    novo = html.split('<section class="disco__album" id="novo-2014">')[1].split("</section>")[0]
    assert '<img class="disco__capa sem-lightbox" src="/r/_assets/images/discografia/novo.webp" alt="Capa de Novo"' in novo
    assert '<span class="disco__ano" aria-hidden="true">2014</span>' in novo
    assert '<h2 class="disco__nome-album">Novo <span class="md-visually-hidden">(2014)</span></h2>' in novo
    assert '<p class="disco__meta">CD · 3 faixas · 1 h 2 min</p>' in novo
    assert 'data-tipo="album" data-id="CCCCCCCCCCCC" data-titulo="Novo" data-rotulo="Ouvir o álbum"' in novo
    assert '<p class="disco__creditos">Estúdio: Alguém · Textos: Outro</p>' in novo
    velho = html.split('id="velho-2000">')[1].split("</section>")[0]
    assert "disco__creditos" not in velho and "disco__capa" not in velho
    assert '<p class="disco__meta">K7 · 1 faixa · 3 min</p>' in velho


def test_faixas_com_tipo_tom_e_bpm(albuns):
    html = d.pagina(albuns, "/r", INFO)
    assert ('<li><a class="disco__linha" data-tipo="arranjo" href="/r/musicas/sonho/">'
            '<span class="disco__n">1</span><span class="disco__cor" aria-hidden="true"></span>'
            '<span class="disco__faixa">Sonho</span>'
            '<span class="disco__tom">Em</span>'
            '<span class="disco__bpm">160 <small>bpm</small></span>'
            '<span class="disco__duracao">61:30</span></a></li>') in html
    # a mesma música noutro álbum, sem BPM dessa gravação: fica vazio
    velho = html.split('id="velho-2000">')[1].split("</section>")[0]
    assert "disco__tom" in velho and "disco__bpm" not in velho
    # música sem tipo nem tom; texto do catálogo escapado
    assert '<a class="disco__linha" data-tipo="sem" href="/r/musicas/fim/">' in html
    assert "Fim &lt;2&gt;" in html and "<2>" not in html
    # faixa sem página no manual: não é ligação
    assert '<li><div class="disco__linha" data-tipo="sem">' in html and "Outra" in html


def test_legenda_so_com_os_tipos_que_aparecem(albuns):
    html = d.pagina(albuns, "/r", INFO)
    legenda = html.split('<p class="disco__legenda">')[1].split("</p>")[0]
    assert "Arranjo" in legenda and "Sem tipo" in legenda and "Original" not in legenda
    assert "BPM" in legenda
    sem = d.pagina([a for a in albuns if a.titulo == "Velho"], "/r", INFO)
    assert "BPM" not in sem.split('<p class="disco__legenda">')[1].split("</p>")[0]


def test_sem_dados_nao_ha_legenda_nem_intervalo_repetido():
    albuns = [d.Album(nome, 1992, "", [d.Faixa("Faixa", "")]) for nome in ("Disco A", "Disco B")]
    html = d.pagina(albuns)
    assert "disco__legenda" not in html and "disco__cor" not in html
    assert "<dt>Ano</dt><dd>1992</dd>" in html and "1992–1992" not in html
    albuns[0].faixas[0].bpm = "120"
    assert "À direita, os BPM da gravação." in d.pagina(albuns)


def test_album_em_producao(albuns):
    html = d.pagina(albuns, "/r", INFO)
    sec = html.split('<section class="disco__album disco__album--producao" id="por-sair">')[1].split("</section>")[0]
    assert '<span class="disco__estado">Em produção</span>' in sec
    assert '<h2 class="disco__nome-album">Por Sair</h2>' in sec
    assert "spotify" not in sec and "disco__faixas" not in sec and "disco__ano" not in sec
    assert html.index('id="por-sair"') < html.index('id="novo-2014"')


def test_em_producao_nao_entra_nas_gravacoes(albuns):
    assert [a.titulo for a, _ in d.gravacoes(albuns, "sonho")] == ["Novo", "Velho"]
    s = d.seccao(albuns, "sonho")
    assert "Por Sair" not in s


def test_so_em_producao(tmp_path):
    f = tmp_path / "d.yaml"
    f.write_text("albuns:\n  - {titulo: Por Sair, estado: producao}\n", encoding="utf-8")
    html = d.pagina(d.carregar(f), "", {})
    assert "<dt>Álbuns</dt><dd>0</dd>" in html and "<dt>Anos</dt>" not in html and "disco__legenda" not in html
