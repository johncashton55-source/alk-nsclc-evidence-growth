# incoming/

Put `alk_extracted_bundle.json` / `.txt` files from `docs/alk_pdf_extractor.html` here, then run

    python scripts/ingest_and_rebuild.py

Accepted bundles move to `processed/`; workbook backups go to `backups/`. Everything in this
folder except this README is gitignored.
