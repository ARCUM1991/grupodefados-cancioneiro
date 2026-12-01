"""Evita uma corrida no plugin `optimize` do Material (9.8.1).

O `on_env` do plugin lança cada imagem numa thread e só depois a tira da
lista de ficheiros do MkDocs. Quando a imagem já está na cache, a thread
acaba quase de imediato e muda o `src_path` do ficheiro para `.cache/...`;
se isso acontecer antes da remoção, o `files.remove` já não o encontra e o
build falha com "'.cache/plugin/optimize/...' not in collection".

A correção dá à thread uma cópia do ficheiro: o objeto que está na lista
nunca muda, e a cópia (que já traz o destino calculado) é a que o plugin
copia para o site no fim.
"""

import copy

from material.plugins.optimize.plugin import OptimizePlugin


def _aplicar():
    original = OptimizePlugin._optimize_image
    if getattr(original, "_sem_corrida", False):
        return  # já aplicada (o MkDocs ou os testes podem carregar isto duas vezes)

    def _optimize_image_numa_copia(self, file, path, config):
        return original(self, copy.copy(file), path, config)

    _optimize_image_numa_copia._sem_corrida = True
    OptimizePlugin._optimize_image = _optimize_image_numa_copia


_aplicar()
