# Processors Service

Document processing pipeline workers. **Not implemented in Version 0.1.**

## Future Responsibilities

- Document normalization (HTML, PDF, plain text)
- Language detection and translation
- OCR (Tesseract, OCRmyPDF)
- Named entity extraction
- Event and relationship extraction
- Geographic resolution
- Deduplication
- Embedding generation

## Pipeline

```
Normalize → Language Detection → Translation → OCR
    → Entity Extraction → Event Extraction → Relationship Extraction
    → Geographic Resolution → Deduplication → Embeddings
    → Database Storage → Search Index → Graph Update → Timeline Update
```

## Status

Placeholder — entity extraction planned for Version 0.2.
