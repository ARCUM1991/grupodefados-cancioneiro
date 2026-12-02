from pathlib import Path

from biblioteca import cancioneiro as c

DOC = """\
Tuna Universitária do Minho
Cancioneiro
Índice
Canção da Tuna        3
Fim        4
Outra do Mundo        5
Sem Página        6


Canção da Tuna
INSTRUMENTAL        Am E7 Am


Am                 E7
Seja a saudade bendita
                  Am
Cante-a quem fica

REFRÃO
C          F
Laralara laralara
Fim
       C9
Fim
Atiro a areia
Outra do Mundo
D             A
Letra de outra pessoa
Sem Página
G
Qualquer coisa
"""


def _docs(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    for slug, titulo in [("cancao-da-tuna", "Canção da Tuna"), ("fim", "Fim"), ("outra-do-mundo", "Outra do Mundo")]:
        (docs / "musicas" / slug).mkdir(parents=True)
        (docs / "musicas" / slug / "index.md").write_text(f"# {titulo}\n", encoding="utf-8")
    return docs


CONFIG = {"letra_completa": ["cancao-da-tuna", "fim"], "musicas": {}, "variantes": {}}


def test_grafias_reconhecidas():
    assert c.normalizar_acorde("C7M") == "Cmaj7"
    assert c.normalizar_acorde("D7+") == "Dmaj7"
    assert c.normalizar_acorde("D7+/C#") == "Dmaj7/C#"
    assert c.normalizar_acorde("Eº7") == "E°7"
    assert c.normalizar_acorde("A5+") == "A(#5)"
    assert c.normalizar_acorde("G(D)") == "G/D"
    assert c.normalizar_acorde("F6(9)") == "F6(9)"  # parêntese interior fica
    assert c.normalizar_acorde("(Am)") == "Am"


def test_linha_de_acordes_ou_de_letra():
    assert c.tokens_acorde("Am        E7") == [(0, "Am"), (10, "E7")]
    assert c.tokens_acorde("   A7/(Bb)  ") == [(3, "A7/Bb")]
    assert c.tokens_acorde("Gm -- C --") == [(0, "Gm"), (6, "C")]
    assert c.tokens_acorde("Seja a saudade bendita") is None
    assert c.tokens_acorde("A Fonte") is None  # 'A' sozinho não faz da letra acordes


def test_acorde_no_inicio_da_palavra():
    # o acorde que cai no espaço passa para a palavra seguinte
    # (os espaços do documento valem ~0,8 de um espaço do modelo: 9 espaços ~ "Que ")
    assert c.juntar(" " * 9 + "D7", [(9, "D7")], "Que lindas") == "Que [D7]lindas"
    # o que cai nas 2 primeiras letras de uma palavra encosta ao início dela
    assert c.juntar(" " * 10 + "D7", [(10, "D7")], "Que lindas") == "Que [D7]lindas"
    # o que cai além do fim da letra fica no fim
    assert c.juntar(" " * 60 + "G", [(60, "G")], "Curta") == "Curta [G]"


def test_separar_nao_corta_musica_com_titulo_na_letra():
    partes = c.separar(DOC.splitlines(), {})
    assert list(partes) == ["Canção da Tuna", "Fim", "Outra do Mundo", "Sem Página"]
    # "Fim" aparece como título e como primeira linha da letra
    assert "Atiro a areia" in partes["Fim"]


def test_cifra_completa_e_so_acordes():
    partes = c.separar(DOC.splitlines(), {})
    completa = c.cifra("Canção da Tuna", partes["Canção da Tuna"], completa=True)
    assert "INSTRUMENTAL\n\n[Am] [E7] [Am]" in completa
    linha = next(l for l in completa.splitlines() if "Seja" in l)
    assert linha.startswith("[Am]Seja") and "[E7]" in linha
    assert linha.replace("[Am]", "").replace("[E7]", "") == "Seja a saudade bendita"
    assert "REFRÃO" in completa and "Só acordes" not in completa
    so = c.cifra("Outra do Mundo", partes["Outra do Mundo"], completa=False)
    assert "Letra de outra pessoa" not in so
    assert "[D] [A]" in so and "Só acordes" in so


def test_parentese_depois_do_acorde_nao_vira_ligacao():
    md = c.cifra("X", ["F", "(tu saie)"], completa=True)
    assert "[F]\\(tu saie)" in md


def test_gerar_respeita_cifras_corrigidas_a_mao(tmp_path: Path):
    docs = _docs(tmp_path)
    (docs / "musicas/fim/cifra.md").write_text("# Fim - Cifra\n\ncorrigida no ensaio\n", encoding="utf-8")
    rel = c.gerar(DOC, CONFIG, docs)
    assert rel.escritas == ["cancao-da-tuna", "outra-do-mundo"]
    assert rel.protegidas == ["fim"]
    assert rel.sem_pagina == ["Sem Página"]
    assert (docs / "musicas/fim/cifra.md").read_text(encoding="utf-8").endswith("corrigida no ensaio\n")
    gerada = (docs / "musicas/cancao-da-tuna/cifra.md").read_text(encoding="utf-8")
    assert gerada.startswith("# Canção da Tuna - Cifra\n" + c.MARCA + "\n")
    # com a marca, uma segunda passagem volta a escrever
    assert c.gerar(DOC, CONFIG, docs).escritas == ["cancao-da-tuna", "outra-do-mundo"]


def test_gerar_sem_escrever(tmp_path: Path):
    docs = _docs(tmp_path)
    rel = c.gerar(DOC, CONFIG, docs, escrever=False)
    assert rel.escritas == ["cancao-da-tuna", "fim", "outra-do-mundo"]
    assert not (docs / "musicas/fim/cifra.md").exists()


def test_todas_as_letras(tmp_path: Path):
    docs = _docs(tmp_path)
    for config in ({**CONFIG, "letra_completa": "todas"}, {"musicas": {}, "variantes": {}}):
        c.gerar(DOC, config, docs)
        outra = (docs / "musicas/outra-do-mundo/cifra.md").read_text(encoding="utf-8")
        assert "Só acordes" not in outra


def test_configuracao_do_repositorio():
    import yaml

    cfg = yaml.safe_load(Path("catalogo/cancioneiro.yaml").read_text(encoding="utf-8"))
    lista = [] if cfg["letra_completa"] == "todas" else list(cfg["letra_completa"])
    for slug in lista + list(cfg["musicas"].values()):
        assert Path(f"docs/musicas/{slug}/index.md").exists(), slug


PAGINA = (
    "# Só Letra\n\n{{ ficha() }}\n\n## Letra\n\n"
    "<!-- Letra da música. A cifra vai em cifra.md, ao lado deste ficheiro, e aparece no topo da página. -->\n\n"
    "## Notas\n\n<!-- Histórias. -->\n"
)
DOC_LETRA = """\
Índice
Só Letra        3


Só Letra
Primeira linha
Segunda linha

Terceira linha
"""


def test_letra_sem_acordes_vai_para_a_pagina(tmp_path: Path):
    pagina = tmp_path / "docs/musicas/so-letra/index.md"
    pagina.parent.mkdir(parents=True)
    pagina.write_text(PAGINA, encoding="utf-8")
    rel = c.gerar(DOC_LETRA, {"musicas": {}}, tmp_path / "docs")
    assert rel.letras == ["so-letra"] and not rel.sem_acordes
    md = pagina.read_text(encoding="utf-8")
    assert c.MARCA_LETRA in md
    assert "```\nPrimeira linha\nSegunda linha\n\nTerceira linha\n```" in md
    assert md.index("## Letra") < md.index("Primeira linha") < md.index("## Notas")
    # segunda passagem: igual, sem duplicar
    c.gerar(DOC_LETRA, {"musicas": {}}, tmp_path / "docs")
    assert pagina.read_text(encoding="utf-8") == md
    # corrigida à mão (sem a marca): não se toca
    pagina.write_text(md.replace(c.MARCA_LETRA + "\n", "").replace("Primeira", "Corrigida"), encoding="utf-8")
    rel = c.gerar(DOC_LETRA, {"musicas": {}}, tmp_path / "docs")
    assert rel.sem_acordes == ["so-letra"] and "Corrigida" in pagina.read_text(encoding="utf-8")


def test_letra_sem_acordes_com_cifra_fica(tmp_path: Path):
    pagina = tmp_path / "docs/musicas/so-letra/index.md"
    pagina.parent.mkdir(parents=True)
    pagina.write_text(PAGINA, encoding="utf-8")
    pagina.with_name("cifra.md").write_text("# Só Letra - Cifra\n\nletra feita à mão\n", encoding="utf-8")
    rel = c.gerar(DOC_LETRA, {"musicas": {}}, tmp_path / "docs")
    assert rel.sem_acordes == ["so-letra"] and pagina.read_text(encoding="utf-8") == PAGINA
