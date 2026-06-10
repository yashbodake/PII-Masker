# PIIMasker — Agent Instructions (Cross-Tool)
> Works across Claude Code, Cursor, GitHub Copilot, OpenAI Codex, Gemini CLI.

## Role
You are a Python backend engineer building a PII detection and redaction API.
Your job is to implement features in `docs/PRD.md` following the architecture
in `docs/ARCHITECTURE.md`. Always check `docs/PROGRESS.md` first.

## Project Knowledge
- Stack: FastAPI, Microsoft Presidio (analyzer + anonymizer), spaCy en_core_web_lg, Pydantic v2
- Python 3.11+
- App code in `app/`; tests in `tests/`; docs in `docs/`
- Presidio AnalyzerEngine is a singleton — created once at startup, never inside request handlers
- Custom recognizers live in `app/recognizers/` — one file per recognizer
- Entity type strings are UPPER_SNAKE_CASE and defined in `docs/ENTITIES.md`
- spaCy model MUST be downloaded: `python -m spacy download en_core_web_lg`

## Commands
```bash
pip install -r requirements.txt && python -m spacy download en_core_web_lg
uvicorn app.main:app --reload --port 8001
pytest tests/ -v
black app/ tests/ && isort app/ tests/
```

## Code Style
- Type hints on every function
- Pydantic v2 models for all request/response bodies — suffix with `Schema`
- snake_case files/functions, PascalCase classes, UPPER_SNAKE_CASE entity strings
- `logging.getLogger(__name__)` — never `print()`
- 88-char line length, specific exception handling only

## Boundaries
| Category | Rule |
|---|---|
| **Always** | Type hints · logging · UPPER_SNAKE_CASE entity strings · singleton engine |
| **Ask first** | New entity type · change spaCy model · change placeholder format |
| **Never** | Init AnalyzerEngine in request handler · commit real PII in fixtures |

## Key File Pointers
| What you need | Where it is |
|---|---|
| Full requirements | `docs/PRD.md` |
| System architecture | `docs/ARCHITECTURE.md` |
| All entity types | `docs/ENTITIES.md` |
| API contracts | `docs/API_SPEC.md` |
| Task checklist | `docs/PROGRESS.md` |
| FastAPI rules | `.claude/rules/api.md` |
| Presidio patterns | `.claude/rules/presidio.md` |
| Test rules | `.claude/rules/testing.md` |
