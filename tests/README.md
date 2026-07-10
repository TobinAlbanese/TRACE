# Tests

Integration and end-to-end tests for TRACE.

## Structure

```
tests/
├── integration/     # API and service integration tests
├── e2e/             # End-to-end workflow tests
└── fixtures/        # Test data based on public-domain content only
```

## Policy

- Use public-domain or synthetic fixture data only
- Never use real intelligence data in tests
- Integration tests require Docker services running

## Running Tests

```bash
# Python (from apps/api)
pytest ../../tests/

# TypeScript (from apps/web)
npm test
```

## Status

Placeholder — tests will be added alongside Version 0.1 implementation.
