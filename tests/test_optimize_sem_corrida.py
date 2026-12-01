"""A imagem que o plugin optimize processa não pode sair da lista de ficheiros."""

import importlib
import os
from types import SimpleNamespace

import pytest
from PIL import Image
from mkdocs.structure.files import File, Files
from material.plugins.optimize.plugin import OptimizePlugin


@pytest.fixture
def imagem(tmp_path):
    docs = tmp_path / "docs"
    (docs / "img").mkdir(parents=True)
    Image.new("RGB", (8, 8), "red").save(docs / "img" / "foto.jpg")
    ficheiro = File("img/foto.jpg", str(docs), str(tmp_path / "site"), True)
    return tmp_path, ficheiro


def _processa(tmp_path, ficheiro):
    plugin = OptimizePlugin()
    plugin.load_config({"cache_dir": str(tmp_path / ".cache")})
    config = SimpleNamespace(config_file_path=str(tmp_path / "mkdocs.yml"))
    assert plugin._is_optimizable(ficheiro)  # calcula o url, como o on_env
    caminho = os.path.join(plugin.config.cache_dir, ficheiro.src_path)
    # a thread do plugin pode acabar antes de o on_env remover o ficheiro
    return plugin._optimize_image(ficheiro, caminho, config)


def test_o_ficheiro_continua_removivel_depois_de_otimizado(imagem):
    import hooks.optimize_sem_corrida as hook

    importlib.reload(hook)  # aplicar duas vezes não pode embrulhar duas vezes
    tmp_path, ficheiro = imagem
    files = Files([ficheiro])

    otimizado = _processa(tmp_path, ficheiro)

    files.remove(ficheiro)  # sem a correção: "... not in collection"
    assert ficheiro.src_uri == "img/foto.jpg"
    assert otimizado.abs_src_path.startswith(str(tmp_path / ".cache"))
    assert otimizado.abs_dest_path == str(tmp_path / "site" / "img" / "foto.jpg")
