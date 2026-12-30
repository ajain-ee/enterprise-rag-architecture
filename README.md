
# Enterprise RAG — learning build

Regulatory & Compliance Copilot over real RBI / CERT-In circulars and SEC filings.
100% local (Ollama), cloud-portable via provider ports. Roadmap: [PLAN.md](PLAN.md).

```bash
uv sync
uv run rag
```

## Corpus setup (needed from Phase 1)

The source PDFs are public documents but are **not committed** to the repo. To work on the corpus
stories, download the 25 seed documents and put them in the `data/landing/` folders:

```bash
mkdir -p data/landing/rbi data/landing/certin
```

- 14 RBI PDFs → `data/landing/rbi/` (download in a browser; RBI blocks scripted downloads)
- 11 CERT-In PDFs → `data/landing/certin/`

Full list with links, expected filenames, page counts and a verification snippet:
[docs/corpus-download-guide.md](docs/corpus-download-guide.md).

## Docs

- [docs/data-platform-scope.md](docs/data-platform-scope.md): Phase 1 / 4 / 5 scope summary
- [docs/architecture.md](docs/architecture.md): target architecture and tool roles
- [docs/cloud-portability-map.md](docs/cloud-portability-map.md): local vs AWS / Azure / GCP
- [docs/adr/](docs/adr/): architecture decision records
