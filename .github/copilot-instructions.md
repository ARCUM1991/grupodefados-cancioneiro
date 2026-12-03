# TUM Manual do Ensaiador - Copilot Instructions

## Project Overview

This is a MkDocs-based documentation site for **Tuna Universitária do Minho** (TUM), providing a comprehensive manual for band directors ("ensaiadores") covering music arrangements, performance history, instruments, and rehearsal techniques. The site is in **Portuguese** and serves as institutional knowledge repository.

## Architecture & Key Components

### MkDocs + Macros Plugin Setup

- **Main config**: `mkdocs.yml` - Material theme with custom features for music documentation
- **Macro variables**: `docs/_data.yaml` defines global variables loaded by `main.py` via mkdocs-macros-plugin
  - `{{ image_poster_dir }}`: Points to `/_assets/images/posters` for festival poster images
  - `{{ cdn_music_dir }}`: CDN URL for audio files (`https://arcum.lon1.cdn.digitaloceanspaces.com/tum/manual-ensaiador/musicas`)
- **Custom JavaScript**: `docs/_assets/javascripts/extra.js` processes chord notation using `markdown-it-chords.js`
- **Navigation**: Explicitly defined in `mkdocs.yml` under `nav:` - new pages must be manually added here

### Content Organization Patterns

#### Music Documentation (`docs/musicas/`)

Each song has its own directory with:

- `index.md`: Main metadata (tonality, tempo, original song, arranger, Spotify embed, author notes)
- `cifra.md`: Chord charts wrapped in `<div class="chords">` - chords in `[Am]` format processed by JS. Not a page of its own (`exclude_docs` in `mkdocs.yml`): `biblioteca/cifras.py` inserts it at the top of the music page (after the Spotify card, before the ficha); old `/musicas/<slug>/cifra/` URLs redirect to `#cifra`. Most are generated from the Tuna's Cancioneiro by `python -m biblioteca.cancioneiro`.
- `guia-vozes.md`: Voice guides using `<audio>` tags with `{{ cdn_music_dir }}` macro for CDN paths
- Optional: `guias.md` for instrumental guides

#### Festival/Performance Documentation (`docs/actuacoes/festivais/`)

- Organized by year: `festivais/YYYY/festival-name.md`
- The data lives in a `festival:` front-matter block at the top of each page (dates, city, organiser, ensaiador, prizes, and each night with its YouTube id and setlist). `biblioteca/festivais_dados.py` renders the details table, the nights, the setlists and the prizes from it; do not write those by hand in the body. Schema and rationale: `specs/2026-11-16-festivais-dados-design.md`.
- Setlist items use the music slug from `catalogo/musicas/` (`{musica: sonho, t: 119}`, `t` = second in the night's video); prizes use the names in `catalogo/premios.yaml`.
- The body keeps only the H1, the poster (`<figure markdown class="cartaz">`) and human text (Notas, "Retrospectiva do Ensaiador", photos).
- From the same data: the palmarés (`festivais/premios.md`), the table of all festivals in `festivais/index.md`, and "Onde a tocámos" on each music page. Data problems are listed as INFO during the build.

## Development Workflow

### Local Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pre-commit install
mkdocs serve  # Local dev server
```

### Pre-commit Hooks

- **Enabled**: trailing-whitespace, yaml validation, markdown-link-check (config: `.markdown-link-check.json`)
- Always run before committing changes

### Deployment

- **Production**: https://manual-ensaiador.tum.pt/ (GitHub Pages with a custom domain, public; the old https://arcum1991.github.io/tum-manual-ensaiador/ redirects there)
- **CI/CD**: Push to `main` triggers `.github/workflows/pages.yml` → `pytest` + `python -m biblioteca validar` + `mkdocs build --strict` → deploy to GitHub Pages
- Build must pass `--strict` mode (no warnings/broken links)

## Project-Specific Conventions

### Markdown Extensions in Use

- **Admonitions**: Use `!!! info` / `!!! warning` / `??? collapsible` blocks (see festival retrospectives)
- **Icons**: FontAwesome via `:fontawesome-brands-youtube:{ .icon }` syntax
- **Mermaid diagrams**: Supported in fenced code blocks (see `como-contribuir.md`)
- **Custom attributes**: `{:target="\_blank"}` for external links, `{width=500}` for images

### Chord Notation

- Write chords as `[Em]`, `[D]`, `[B7]` in `cifra.md` files within `<div class="chords">`
- JavaScript automatically highlights chords (don't use manual `<mark>` tags)
- Supports complex chords: `[Am7/G]`, `[Dsus4]`, etc.

### File Naming & Paths

- **Festival files**: Use lowercase-with-hyphens: `xxiii-tuist.md`, `xxx-tagides.md`
- **Year directories**: 4-digit format `2024/`, `1994/`, etc.
- **Posters**: Must exist at `docs/_assets/images/posters/YYYY/` matching festival slug
- **Audio files**: Hosted on CDN (not in repo), referenced via macro

### Portuguese Language Defaults

- All content is in Portuguese
- Use proper diacritics: "Actuações", "Música", "Tágides"
- Site search is configured for Portuguese (`lang: pt`)

## Common Tasks

### Adding a New Festival

1. Create `docs/actuacoes/festivais/YYYY/festival-slug.md` with standard template
2. Add poster to `docs/_assets/images/posters/YYYY/festival-slug.jpg`
3. Update `docs/actuacoes/festivais/YYYY/index.md` with link
4. Add to `mkdocs.yml` navigation under `Festivais:` section

### Adding a New Song

1. Create directory `docs/musicas/song-name/` with `index.md`, `cifra.md`
2. Add to `docs/musicas/index.md` list
3. Upload audio to CDN if providing voice guides
4. Update `mkdocs.yml` nav if it should appear in navigation

### Working with #TODO Markers

- Search codebase for `#TODO` - these mark incomplete/unvalidated information
- Replace with accurate content when known, remove marker after validation

## Integration Points

- **DigitalOcean Spaces CDN**: Audio files hosted externally (read-only for this repo)
- **GitHub Issues**: Bug reports and enhancement requests
- **GitHub Discussions**: Musical/organizational discussions (separate from code)
- **Spotify**: Embedded players for song references
- **YouTube**: Performance video embeds with timestamp links

## Validation & Quality

- **Link checking**: Pre-commit hook validates all markdown links
- **YAML validation**: mkdocs.yml must be valid before commits
- **Build validation**: CI runs `mkdocs build --strict` - zero tolerance for warnings
- **nav sync**: If adding pages, always update `mkdocs.yml` nav or they won't appear

## Team Access

- Contributors must be in GitHub team `@tum-ensaiadores` in org `ARCUM1991`
- Access controlled via `allowed_emails.txt` for production site
