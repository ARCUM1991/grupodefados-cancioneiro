from pathlib import Path

import pytest
import yaml

from biblioteca import catalogo
from biblioteca.catalogo import Catalogo, Colecao, Ficheiro, Musica
from biblioteca.nomes import nome_blob, slugificar


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("Dó Menor Entunado", "do-menor-entunado"),
        ("  O   Tejo corre no Tejo ", "o-tejo-corre-no-tejo"),
        ("Gerês Tónico", "geres-tonico"),
        ("Doña Ubenza", "dona-ubenza"),
        ("Nem às paredes confesso!", "nem-as-paredes-confesso"),
        ("[IMPRIMIR]", "imprimir"),
    ],
)
def test_slugificar(texto, esperado):
    assert slugificar(texto) == esperado


def test_nome_blob():
    assert nome_blob("Essenciasung - Sax Tenor 1.pdf") == "essenciasung-sax-tenor-1.pdf"
    assert nome_blob("Guia Voz.MP3") == "guia-voz.mp3"
    assert nome_blob("sem extensao") == "sem-extensao"


def _cat(**kw) -> Catalogo:
    cat = Catalogo(instrumentos={"bandolim": "Bandolim", "vozes": "Vozes"})
    m = Musica(slug="essencia", titulo="Essência", **kw)
    cat.musicas["essencia"] = m
    cat.origem_ficheiros["essencia"] = "essencia"
    return cat


def _f(**kw) -> Ficheiro:
    base = dict(
        tipo="guia",
        titulo="Bandolim",
        caminho="musicas/essencia/guias/bandolim/guia.pdf",
        instrumento="bandolim",
    )
    base.update(kw)
    return Ficheiro(**base)


def test_catalogo_valido_nao_tem_erros():
    assert catalogo.validar(_cat(ficheiros=[_f()])) == []


@pytest.mark.parametrize(
    "ficheiro,fragmento",
    [
        (_f(tipo="video"), "tipo 'video' inválido"),
        (_f(instrumento="kazoo"), "instrumento 'kazoo'"),
        (_f(instrumento=None), "não tem instrumento"),
        (_f(voz="soprano", instrumento="vozes"), "voz 'soprano' inválida"),
        (_f(voz="baixo"), "só faz sentido com instrumento 'vozes'"),
        (_f(caminho="musicas/essencia/guias/Bandolim/guia.pdf"), "inválido"),
        (_f(caminho="musicas/essencia/guias/bandolim/guiá.pdf"), "inválido"),
        (_f(caminho="musicas/essencia/guias/bandolim/a guia.pdf"), "inválido"),
        (_f(caminho="musicas/essencia/../outra/guia.pdf"), "inválido"),
        (_f(caminho="/musicas/essencia/guia.pdf"), "inválido"),
        (_f(caminho="musicas/outra/guias/bandolim/guia.pdf"), "devia começar por"),
    ],
)
def test_validar_ficheiro_invalido(ficheiro, fragmento):
    erros = catalogo.validar(_cat(ficheiros=[ficheiro]))
    assert any(fragmento in e for e in erros), erros
    assert all("musicas/essencia.yaml" in e for e in erros)


def test_validar_estado_e_ficha():
    erros = catalogo.validar(_cat(estado="activo", ficha={"cor": "azul"}))
    assert any("estado 'activo' inválido" in e for e in erros)
    assert any("campo de ficha 'cor'" in e for e in erros)


def test_validar_slug_diferente_do_ficheiro():
    cat = _cat()
    cat.origem_ficheiros["essencia"] = "essência"
    assert any("não coincide" in e for e in catalogo.validar(cat))


def test_validar_caminho_repetido_entre_musica_e_colecao():
    cat = _cat(ficheiros=[_f(), _f()])
    assert any("repetido" in e for e in catalogo.validar(cat))

    cat = _cat()
    cat.colecoes["x"] = Colecao(
        slug="x", titulo="X", ficheiros=[_f(caminho="musicas/essencia/a.pdf")]
    )
    assert any("pertence a uma música" in e for e in catalogo.validar(cat))


def test_guardar_e_carregar(tmp_path: Path):
    (tmp_path / "config.yaml").write_text("base_url: https://exemplo.test/material\n")
    (tmp_path / "instrumentos.yaml").write_text("bandolim: Bandolim\nvozes: Vozes\n")
    (tmp_path / "colecoes.yaml").write_text(
        "cancioneiros:\n  titulo: Cancioneiros\n  ficheiros:\n"
        "    - {tipo: outro, titulo: Actual, caminho: cancioneiros/actual.pdf}\n"
    )
    m = Musica(
        slug="essencia",
        titulo="Essência",
        estado="repertorio",
        nomes_alternativos=["Essencia"],
        ficha={"tonalidade": "Am", "letra": "Pélvis"},
        ficheiros=[_f(origem="GUIAS/Bandolim/Essência/guia.pdf")],
        drive=["Partituras/Essência"],
    )
    destino = catalogo.guardar_musica(tmp_path, m)
    assert "Essência" in destino.read_text(encoding="utf-8")  # sem escapes unicode

    cat = catalogo.carregar(tmp_path)
    assert cat.musicas["essencia"] == m
    assert cat.config["base_url"] == "https://exemplo.test/material"
    assert cat.colecoes["cancioneiros"].ficheiros[0].caminho == "cancioneiros/actual.pdf"
    assert catalogo.validar(cat) == []
    # a página por omissão não é escrita
    assert "pagina" not in yaml.safe_load(destino.read_text(encoding="utf-8"))


def test_carregar_yaml_invalido_indica_o_ficheiro(tmp_path: Path):
    (tmp_path / "musicas").mkdir()
    mau = tmp_path / "musicas" / "x.yaml"
    mau.write_text("slug: [x\n")
    with pytest.raises(catalogo.ErroCatalogo) as e:
        catalogo.carregar(tmp_path)
    assert "x.yaml" in str(e.value)

    # um campo que não conhecemos seria apagado ao regravar: recusa-se
    mau.write_text("slug: x\ntitulo: X\nnotas: importante\n")
    with pytest.raises(catalogo.ErroCatalogo, match="notas"):
        catalogo.carregar(tmp_path)

    mau.write_text("slug: x\ntitulo: X\nficheiros:\n  - {tipo: guia}\n")
    with pytest.raises(catalogo.ErroCatalogo) as e:
        catalogo.carregar(tmp_path)
    assert "titulo" in str(e.value)


def test_musica_da_pagina_tambem_fora_de_musicas():
    # o cabeçalho da música vai para a página de cada música do catálogo, mesmo
    # quando ela vive fora de musicas/ (as do Labs)
    cat = Catalogo(config={}, instrumentos={})
    cat.musicas["sonho"] = Musica(slug="sonho", titulo="Sonho", estado="repertorio")
    cat.musicas["nova"] = Musica(slug="nova", titulo="Nova", estado="labs", pagina="labs/musicas/nova/index.md")
    assert catalogo.musica_da_pagina(cat, "musicas/sonho/index.md").slug == "sonho"
    assert catalogo.musica_da_pagina(cat, "labs/musicas/nova/index.md").slug == "nova"
    assert catalogo.musica_da_pagina(cat, "musicas/nova/index.md") is None
    assert catalogo.musica_da_pagina(cat, "musicas/sonho/partitura.md") is None


def test_instrumental_guardado_e_lido(tmp_path: Path):
    (tmp_path / "config.yaml").write_text("base_url: https://exemplo.test/material\n")
    (tmp_path / "instrumentos.yaml").write_text("bandolim: Bandolim\n")
    m = Musica(slug="canon-d", titulo="Canon D", instrumental=True)
    destino = catalogo.guardar_musica(tmp_path, m)
    assert yaml.safe_load(destino.read_text(encoding="utf-8"))["instrumental"] is True
    assert catalogo.carregar(tmp_path).musicas["canon-d"].instrumental is True
    # por omissão não se escreve
    sem = catalogo.guardar_musica(tmp_path, Musica(slug="sonho", titulo="Sonho"))
    assert "instrumental" not in yaml.safe_load(sem.read_text(encoding="utf-8"))
