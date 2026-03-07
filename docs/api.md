# API Reference

## Base URL

- Development backend: `http://localhost:8000`
- Production backend is typically exposed behind `/api`

## Authentication

- Requests may use `X-User-Id`
- Requests may use `X-User-Name`
- In non-production mode, some flows fall back to a development user

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/auth/me` | Returns the current user context |
| `POST` | `/question/generate` | Extracts a question from an uploaded file and generates a similar practice question |
| `POST` | `/question/hints` | Generates the next hint for a question |
| `POST` | `/question/submit` | Persists an answer submission |
| `POST` | `/question/check` | Persists and evaluates an answer |
| `POST` | `/question/feedback` | Returns detailed feedback for an answer |
| `POST` | `/question/search` | Semantic search over indexed questions |
| `DELETE` | `/question/flag/{question_id}` | Flags and deletes an AI-generated question |

## Notes

- Uploaded files must be PDF, PNG, or JPEG for question generation.
- OpenAPI docs are available at `/docs` outside production mode.
