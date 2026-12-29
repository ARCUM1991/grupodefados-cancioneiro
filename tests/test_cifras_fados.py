import json
from pathlib import Path
from biblioteca import cifras


def test_fado_da_noite_preserves_written_key_and_repeats():
    from biblioteca import catalogo
    song = catalogo.carregar('catalogo').musicas['fado-da-noite']
    assert song.ficha['tonalidade'] == 'Bm'
    assert song.ficheiros[0].instrumento == 'guitarra-portuguesa'
    text = cifras.ficheiro(Path('docs'), song.slug).read_text()
    assert '‖: [Em] | [A] | [D] | [D/F#] | [Em7] | [F#7] :‖ [Bm]' in text
    assert text.count('· 2 VEZES') == 2
    assert '[F#/C#]' in text and '[A/C#]' in text


def test_all_29_pdf_entries_have_inline_chords():
    pages=json.loads(Path('fontes/paginas-cancioneiro.json').read_text())
    for p in pages:
        text=cifras.ficheiro(Path('docs'),p['slug']).read_text()
        assert f'data-source-page="{p["pagina_pdf"]}"' in text
        assert '[' in text and 'class="chords"' in text
        assert '•' not in text
        assert '## Cifra' in cifras.seccao(text)


def test_supplied_images_are_preserved_and_manual_cifras_are_not_overwritten():
    import yaml
    sources=json.loads(Path('catalogo/cifras-fornecidas.json').read_text())
    assert len(sources)==12
    for slug,image in sources.items():
        assert (Path('docs')/image).read_bytes().startswith(b'\x89PNG')
        text=cifras.ficheiro(Path('docs'),slug).read_text()
        assert 'preservar edição manual' in text
        assert 'remover esta marca' not in text
        assert '[' in text
    for slug,key in [('asas-brancas','Dm'),('o-meu-desejo','Dm'),('cancao-das-lagrimas','Am')]:
        data=yaml.safe_load(Path(f'catalogo/musicas/{slug}.yaml').read_text())
        assert data['ficha']['tonalidade']==key
    lyrics=cifras.ficheiro(Path('docs'),'cancao-das-lagrimas').read_text()
    assert 'De tantos' in lyrics and '^' not in lyrics
    diminished=cifras.ficheiro(Path('docs'),'meu-fado').read_text()
    assert all(c in diminished for c in ['[F°]','[E°]','[D#°]','[C#°]'])
