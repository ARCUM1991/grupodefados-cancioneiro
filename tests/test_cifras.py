from pathlib import Path

from biblioteca import cifras

CIFRA = """# Sonho - Cifra
<!-- Gerada a partir do Cancioneiro. Se corrigires esta cifra à mão, apaga esta linha. -->

<div class="chords">

[Em]Vieste tão de repente

</div>
"""

PAGINA = """# Sonho

<div class="spotify" data-id="x"></div>

<table class="ficha">
<tr><th>Estado</th><td>…</td></tr>
</table>

## Material

…
"""


# A mesma cifra, corrigida à mão (sem a marca do Cancioneiro).
CIFRA_MAO = CIFRA.replace("Gerada a partir do Cancioneiro. Se corrigires esta cifra à mão, apaga esta linha.", "Revista no ensaio.")


def test_seccao_sem_titulo_nem_marca():
    s = cifras.seccao(CIFRA_MAO, "https://github.com/x/edit/main/docs/musicas/sonho/cifra.md")
    assert s.startswith("## Cifra {#cifra}\n")
    assert s.index("[Em]Vieste") < s.index("Corrigir a cifra")  # a correcção fica no fim
    assert "# Sonho - Cifra" not in s and "<!--" not in s
    assert '<a href="https://github.com/x/edit/main/docs/musicas/sonho/cifra.md"' in s
    assert "[Em]Vieste" in s
    assert "Corrigir a cifra" not in cifras.seccao(CIFRA_MAO)  # sem endereço, sem ligação


def test_cifra_do_cancioneiro_corrige_se_no_cancioneiro():
    # uma correcção no ficheiro perdia-se na importação seguinte: sem ligação para o editar
    s = cifras.seccao(CIFRA, "https://github.com/x/edit/main/docs/musicas/sonho/cifra.md")
    assert cifras.do_cancioneiro(CIFRA) and not cifras.do_cancioneiro(CIFRA_MAO)
    assert "Corrigir a cifra" not in s and "github.com" not in s
    assert "vem do Cancioneiro da Tuna" in s


def test_cifra_antes_da_ficha_e_depois_do_spotify():
    out = cifras.inserir(PAGINA, cifras.seccao(CIFRA))
    assert out.index('class="spotify"') < out.index("## Cifra") < out.index('<table class="ficha">') < out.index("## Material")
    # sem ficha: antes da primeira secção
    sem_ficha = cifras.inserir("# T\n\nTexto.\n\n## Notas\n", "## Cifra\n")
    assert sem_ficha.index("## Cifra") < sem_ficha.index("## Notas")
    assert cifras.inserir("# T\n", "## Cifra\n").endswith("## Cifra\n")


def test_enderecos_antigos_reencaminham(tmp_path: Path):
    docs, site = tmp_path / "docs", tmp_path / "site"
    (docs / "musicas/sonho").mkdir(parents=True)
    (docs / "musicas/sonho/cifra.md").write_text(CIFRA, encoding="utf-8")
    (docs / "musicas/fim").mkdir(parents=True)  # sem cifra
    assert cifras.redirecionar(site, docs) == 1
    html = (site / "musicas/sonho/cifra/index.html").read_text(encoding="utf-8")
    assert 'http-equiv="refresh" content="0; url=../#cifra"' in html
    assert not (site / "musicas/fim/cifra").exists()
    assert cifras.tem_cifra(docs, "sonho") and not cifras.tem_cifra(docs, "fim")


def test_capa_mantem_o_titulo_como_primeiro_h1():
    md = "# Sonho\n\n{{ ficha() }}\n"
    out = cifras.capa(md, ["Em", "160bpm", "", "Por classificar"])
    assert out.startswith("# Sonho { .musica-capa__titulo }\n")
    assert '<ul class="musica-capa__pilulas"><li>Em</li><li>160bpm</li><li>Por classificar</li></ul>' in out
    # sem pílulas, a faixa fecha na mesma; sem título, nada muda
    assert '<div class="musica-capa__fim"></div>' in cifras.capa(md, [])
    assert cifras.capa("Sem título\n", ["Em"]) == "Sem título\n"
