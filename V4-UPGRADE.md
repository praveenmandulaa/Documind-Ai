# V4.0 foundation
Reconstructed from the V3 archive and V3.0.1 patch, not the live Git repository. Review local changes before overwriting. No new database migration. Existing data volumes must remain intact.

Adds English local OCR for image uploads and textless PDF pages, bounded to 10 OCR pages per PDF, 100 PDF pages, 16M image pixels and 20 seconds per OCR call. Mixed text/image pages with nonempty text are not OCRed. Images are indexed as extracted text, not native vision. Original images are not retained. OCR may be inaccurate. Adds authenticated structured document statistics and preview UI. Indexed word counts include overlapping chunks. Preserves provider retry code and defaults to Gemini Flash Lite. MCP, model-driven agents, native vision and semantic evaluation are not included yet.

Build: docker compose up -d --build --no-deps backend frontend
Test: docker compose exec backend pytest -v
Check normal PDF, scanned PDF, PNG, document preview and cross-account isolation. Existing schema stays at 0003. Do not use docker compose down -v.
