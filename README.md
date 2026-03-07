# ETH Arena

ETH Arena is an AI-assisted exam preparation platform for ETH Zurich students. It turns static course material into an interactive practice workflow: students upload exam PDFs, visually select a question region, receive a semantically related practice question, and get hints, correctness checks, and structured feedback through a hybrid retrieval-and-generation backend.

The project combines a modern Next.js frontend, a FastAPI backend, local vector embeddings, Qdrant-based semantic retrieval, PostgreSQL persistence, and Google Gemini for higher-level tutoring and content generation tasks.

## Highlights

- PDF-to-practice workflow with in-browser page rendering and visual region selection
- Hybrid retrieval/generation pipeline backed by Qdrant and Gemini
- Support for numeric, true/false, multiple-choice, and open-ended answers
- Progressive hinting, answer checking, and feedback generation
- Local ONNX embeddings paired with cloud LLM reasoning
- Dockerized multi-service runtime for development and production-style deployments

## Product Workflow

The primary user journey is:

1. Open the landing page and enter the study workspace at `/dashboard`
2. Upload a PDF containing exam or study material
3. Let the frontend render pages locally in the browser using PDF.js
4. Drag-select a region containing a question
5. Upload that cropped image to the backend
6. Extract the source question structure with Gemini
7. Retrieve similar questions from Qdrant, or generate a new one if retrieval is weak or too similar
8. Answer the generated practice question with a type-specific UI
9. Receive hints, answer validation, solution visibility, and feedback

## System Architecture

```text
                                   +----------------------+
                                   |   Google Gemini API  |
                                   |  extraction, hints,  |
                                   |  checking, feedback, |
                                   |  generation          |
                                   +----------+-----------+
                                              ^
                                              |
                                              |
+---------------------+      HTTP/API      +--+-------------------+
|  Next.js Frontend   +-------------------->+   FastAPI Backend    |
|  React 19           |                     |   app/main.py        |
|  App Router         |<--------------------+   routers + services |
+----------+----------+   questions/feedback+--+-----------+-------+
           |                                         |           |
           | client-side PDF render                  |           |
           v                                         |           |
  +----------------------+                           |           |
  | PDF.js + crop logic  |                           |           |
  +----------------------+                           |           |
                                                      v           v
                                           +----------------+  +----------------+
                                           |    Qdrant      |  |   PostgreSQL   |
                                           | vector search  |  | answer storage |
                                           +----------------+  +----------------+
```

## Why This Project Is Interesting

- **Visual-first interaction**: users do not manually transcribe problems; they crop questions directly from rendered PDFs.
- **Hybrid intelligence model**: embeddings run locally through ONNX, while Gemini handles reasoning-heavy tutoring tasks.
- **Retrieval with generation fallback**: the system prefers semantically similar existing questions, but generates new practice items when retrieval is not good enough.
- **Tutoring-oriented UX**: hints become progressively more specific, and AI-generated feedback compares user answers against expected answers rather than only returning a raw score.
- **Operational maturity**: the repository includes multi-service Docker orchestration, production image builds, deploy scripts, tests, and project-level documentation.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, App Router |
| Styling / UI | Tailwind CSS v4, Radix UI, shadcn-style components, Sonner |
| Rich Content | TipTap, KaTeX, `react-markdown`, `remark-math`, `rehype-katex` |
| PDF Rendering | `pdfjs-dist` |
| Backend | FastAPI, Pydantic v2, `pydantic-settings`, `asyncpg` |
| Vector Search | Qdrant |
| Relational Storage | PostgreSQL |
| AI / LLM | Google Gemini (`gemini-2.5-flash`) |
| Embeddings | `onnx-community/embeddinggemma-300m-ONNX`, ONNX Runtime |
| Infra | Docker, Docker Compose, Traefik |
| Backend Tests | pytest, pytest-asyncio, httpx |
| Frontend Tests | Vitest, Testing Library, jsdom |

## Repository Layout

```text
.
├── backend/                  # FastAPI service and backend tests
│   ├── app/
│   │   ├── api/              # HTTP routers
│   │   ├── db/               # PostgreSQL and Qdrant access
│   │   ├── schemas/          # Pydantic API contracts
│   │   ├── ai.py             # Gemini orchestration and question pipeline
│   │   ├── embedding.py      # Lazy-loaded ONNX embedding model
│   │   └── main.py           # FastAPI app bootstrap
│   ├── tests/                # Backend smoke and schema tests
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/                 # Next.js application
│   ├── app/                  # App Router pages
│   ├── components/           # UI and feature components
│   ├── hooks/                # React hooks
│   ├── lib/                  # API client and service layer
│   └── public/               # Static assets and PDF worker
├── docs/                     # Architecture, API, deployment, development docs
├── scripts/                  # Deploy scripts and data utilities
│   ├── data/                 # Qdrant ingestion and parsing scripts
│   ├── deploy.sh
│   ├── full-deploy.sh
│   ├── undeploy.sh
│   └── update-and-deploy.sh
├── compose.yaml              # Local development stack
├── compose.build.yaml        # Production image build stack
├── compose.prod.yaml         # Production runtime stack
├── Makefile                  # Project-level developer commands
└── .env.example              # Environment template
```

## Frontend Architecture

The frontend is a Next.js App Router application built around two primary experiences:

- `/`: a marketing/landing page with product messaging and supporting UI sections
- `/dashboard`: the main interactive exam-practice workspace

### Core Frontend Routes

| Route | Purpose |
| --- | --- |
| `/` | Landing page and product entry point |
| `/dashboard` | Main study workflow: PDF upload, crop selection, question answering |
| `/dashboard/courses/[slug]` | Course-detail scaffold for future exam-bank browsing |

### Frontend Design Notes

- The dashboard is a large client component that orchestrates PDF state, crop selection, question state, answer state, hints, feedback, and flagging.
- PDF rendering happens entirely in the browser via `pdfjs-dist`.
- The selected PDF region is rasterized client-side to a PNG before being uploaded to the backend.
- Open-ended answers are captured with TipTap, while objective answers use specialized UI controls.
- Math and formatted content are rendered with KaTeX-related libraries and custom rendering helpers.

### Frontend Service Layer

The frontend communicates with the backend through a thin explicit service layer:

- `frontend/lib/fetching.ts`: base API client and JSON helpers
- `frontend/lib/services/questionsService.ts`: question generation, hints, checking, feedback
- `frontend/hooks/use-greeting.ts`: lightweight authenticated greeting fetch

The frontend now fails fast if `NEXT_PUBLIC_BACKEND_URL` is missing, which prevents accidental fallback to a production API from local development.

## Backend Architecture

The backend is a FastAPI service with lightweight modular separation:

- `app/main.py`: application construction, lifespan management, CORS setup
- `app/api/`: route handlers for auth, AI-backed flows, and question operations
- `app/db/`: storage adapters for PostgreSQL and Qdrant
- `app/schemas/`: Pydantic request/response contracts
- `app/ai.py`: orchestration for extraction, retrieval, generation, hinting, checking, and feedback
- `app/embedding.py`: lazy-loaded local embedding model

### API Routers

| Router | Prefix | Responsibility |
| --- | --- | --- |
| `auth` | `/auth` | Current user extraction and identity introspection |
| `ai` | `/question` | Generate question, hints, submit/check answers, feedback |
| `question` | `/question` | Semantic search and AI-question flag/delete |

### Backend Design Notes

- Application startup initializes both Qdrant collection state and the PostgreSQL connection pool.
- Qdrant and PostgreSQL startup paths now include retry behavior so the backend is more robust during container orchestration.
- The Gemini client is created lazily, which prevents backend boot from failing immediately when the API key is absent during non-AI flows.
- The ONNX embedding model is also loaded lazily, reducing boot-time fragility and making API startup more predictable.

## Data Layer

ETH Arena uses two complementary persistence layers.

### PostgreSQL

PostgreSQL acts as the transactional system of record for answer submissions.

The backend creates the `answers` table automatically on startup if it does not yet exist:

| Column | Purpose |
| --- | --- |
| `id` | Primary key UUID |
| `value` | Submitted answer payload as text |
| `question_id` | Associated question UUID |
| `user_id` | User identifier from request headers |
| `created_at` | Submission timestamp |

Indexes are created for:

- `user_id`
- `question_id`

There is currently no migration framework; schema bootstrap happens in application code.

### Qdrant

Qdrant stores embedded question vectors and associated metadata for semantic retrieval.

Collection naming follows the pattern:

```text
questions_<embeddingSize>
```

With the current default configuration, this is typically:

```text
questions_768
```

Qdrant payloads may include:

- source file path
- question ID
- question type
- point value
- normalized question JSON
- validated answer payload
- extracted final answer text
- embedding model metadata

### Embedding Pipeline

Embeddings are generated locally with ONNX Runtime using:

```text
onnx-community/embeddinggemma-300m-ONNX
```

Key characteristics:

- lazy model loading on first use
- Hugging Face-backed model asset download
- local embedding generation, independent of Gemini
- vectors used for similarity search in Qdrant

## AI Workflow

Gemini powers the reasoning-heavy parts of the platform. The backend currently targets:

```text
gemini-2.5-flash
```

### Gemini-Powered Features

| Capability | Description |
| --- | --- |
| Question extraction | Converts uploaded PDF/image snippets into structured question JSON |
| Similar-question generation | Generates a new question when vector retrieval is weak or too similar |
| Hint generation | Produces progressive hints based on prior hints |
| Answer checking | Evaluates open-ended user answers |
| Feedback generation | Produces structured comparison feedback between user and expected answers |

### Prompting Strategy

- Prompt outputs are JSON-first wherever possible
- Several endpoints request `application/json` responses directly
- The extraction prompt enforces structured nested question output and explicitly skips visually dependent questions such as diagrams and graphs
- Prompt documentation lives in `docs/prompts/extraction.md`

## Hybrid Retrieval and Generation Pipeline

The project’s most important technical mechanism is its retrieval-and-generation flow:

1. Extract a source question from the selected PDF/image region
2. Embed the question text locally
3. Query Qdrant for semantically similar questions
4. Filter results by similarity thresholds
5. If strong candidates exist, return retrieved practice questions
6. If candidates are too weak or too close, generate a new question with Gemini
7. Persist new generated questions back into the vector store for future reuse

This approach reduces unnecessary generation while still allowing the system to create fresh practice material when the database lacks a good match.

## API Overview

The backend exposes the following core endpoints.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/auth/me` | Returns the current request user context |
| `POST` | `/question/generate` | Extracts a source question from an uploaded file and returns a generated/retrieved practice question |
| `POST` | `/question/hints` | Returns the next hint for a question |
| `POST` | `/question/submit` | Persists an answer submission |
| `POST` | `/question/check` | Persists and evaluates an answer |
| `POST` | `/question/feedback` | Returns detailed feedback for an answer |
| `POST` | `/question/search` | Performs semantic search across indexed questions |
| `DELETE` | `/question/flag/{question_id}` | Flags and deletes an AI-generated question |

Outside production, OpenAPI documentation is available at:

```text
/docs
```

For a more compact API reference, see `docs/api.md`.

## Authentication Model

The current auth model is header-based.

Expected headers:

- `X-User-Id`
- `X-User-Name`

Behavior:

- non-production mode allows a development fallback user for some flows
- production mode requires a valid user ID header and disables that fallback

## Environment Variables

The repository uses a mix of documented environment variables and additional tunables exposed through backend settings.

### Core Variables

| Variable | Purpose |
| --- | --- |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | PostgreSQL database name |
| `POSTGRES_HOST` | PostgreSQL host |
| `POSTGRES_PORT` | PostgreSQL port |
| `QDRANT_HOST` | Qdrant host |
| `QDRANT_PORT` | Qdrant port |
| `GEMINI_API_KEY` | Required for AI-backed endpoints |
| `FRONTEND_URL` | CORS allow-origin used by the backend |
| `BACKEND_URL` | Backend base URL used to derive the frontend API URL |
| `DOCKER_BACKEND_IMAGE` | Production backend image name/tag |
| `DOCKER_FRONTEND_IMAGE` | Production frontend image name/tag |
| `PRODUCTION` | Enables production-specific backend behavior |
| `NEXT_PUBLIC_BACKEND_URL` | Browser-visible backend base URL used by the frontend |

### Backend Tuning Variables

These are supported in code even if they are not all explicitly documented in `.env.example`:

- `QDRANT_TIMEOUT`
- `SERVICE_STARTUP_RETRIES`
- `SERVICE_STARTUP_BACKOFF_SECONDS`
- `EMBEDDINGSIZE`
- `QDRANTQUESTIONSEARCHLIMIT`
- `QDRANTQUESTIONSEARCHTHRESHOLD`
- `EMBEDDING_MODEL_ID`

### Frontend Test Variable

| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_ENV` | When set to `test`, selected frontend service flows can use mock behavior |

## Local Development

### Recommended Path: Full Stack with Docker Compose

1. Copy `.env.example` to `.env`
2. Fill in the required values
3. Start the full stack:

```bash
make dev
```

This launches:

- frontend at `http://localhost:3000`
- backend at `http://localhost:8000`
- PostgreSQL at `localhost:5432`
- Qdrant at `http://localhost:6333`

### Frontend-Only Local Work

```bash
cd frontend
pnpm install
pnpm dev
```

### Backend-Only Local Work

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

When running the backend outside Docker, make sure your environment points to reachable PostgreSQL and Qdrant hosts.

## Makefile Commands

The repository exposes the following root-level commands:

```bash
make dev                 # start local development stack
make build               # build production images
make deploy              # start production compose stack
make down                # stop local development stack
make prod-down           # stop production stack
make restart             # rebuild and restart local stack
make logs                # tail local stack logs
make clean               # remove local and prod volumes
make test-backend        # run backend pytest suite
make test-frontend       # run frontend vitest suite
make typecheck-frontend  # run frontend TypeScript check
```

## Testing and Verification

The repository now includes automated verification for both services.

### Backend Verification

- pytest-based API and schema smoke tests
- current test targets include:
  - auth header extraction
  - question search route behavior
  - Qdrant payload-to-schema mapping

Run with:

```bash
make test-backend
```

### Frontend Verification

- Vitest + Testing Library for service and hook coverage
- current test targets include:
  - API client base URL handling
  - question service generation/check behavior
  - greeting hook behavior

Run with:

```bash
make test-frontend
make typecheck-frontend
```

### Verified Working State

This repository has been verified with:

- backend tests passing via `pytest`
- frontend tests passing via `vitest`
- frontend typecheck passing via `tsc --noEmit`
- frontend production build passing via `next build`
- development stack startup passing via `docker compose -f compose.yaml up --build -d`
- production image build passing via `docker compose -f compose.build.yaml build`

## Docker and Deployment

### Compose Files

| File | Purpose |
| --- | --- |
| `compose.yaml` | Local development stack |
| `compose.build.yaml` | Production image build pipeline |
| `compose.prod.yaml` | Production runtime topology |

### Production Routing

The production stack uses Traefik as a reverse proxy:

- `/` routes to the frontend
- `/api` routes to the backend through a strip-prefix middleware

In the provided production compose configuration, Traefik listens on:

```text
:8080
```

### Deployment Scripts

| Script | Purpose |
| --- | --- |
| `scripts/deploy.sh` | Build and launch the production stack |
| `scripts/update-and-deploy.sh` | Pull latest code and deploy |
| `scripts/full-deploy.sh` | Undeploy, pull latest code, then deploy |
| `scripts/undeploy.sh` | Stop the production stack |

These scripts are intended for server-side operations and assume a deployment-specific SSH key path.

## Data Utilities

The repository includes ingestion and parsing utilities under `scripts/data/`.

### Available Utilities

| Script | Purpose |
| --- | --- |
| `scripts/data/parse_questions.py` | Parse and inspect `question.json` files |
| `scripts/data/parse_answers.py` | Merge `question.json` and `answer.json` payloads |
| `scripts/data/fill_qdrant.py` | Flatten questions, embed them, and populate Qdrant |

### Data Utility Capabilities

- parse paired exam data exports
- flatten nested question trees and sub-questions
- sanitize answer artifacts before embedding
- preserve metadata in Qdrant payloads
- support deterministic point identifiers for indexing
- support batching and hardware-aware local embedding execution

These tools assume a local exam export format containing paired `question.json` and `answer.json` files.

## Notable Implementation Details

### In-Browser PDF Crop Capture

The dashboard renders uploaded PDFs locally and creates cropped selection images in-browser before upload. This keeps the interaction immediate and reduces the amount of content sent to the backend.

### Local Embeddings, Remote Reasoning

Semantic search is backed by local embeddings, while Gemini is reserved for extraction, generation, tutoring, and evaluation. This separation is a strong architectural choice for cost and latency control.

### Progressive Hinting

Hints are generated with knowledge of previous hints so the system can become incrementally more specific without immediately revealing the answer.

### Mixed Validation Strategy

Objective answers can be checked quickly in the frontend while still being submitted to the backend for persistence. Open-ended answers can be delegated to AI-backed evaluation.

### AI Governance Touchpoint

AI-generated questions can be flagged and deleted, while non-AI questions are protected from deletion.

## Caveats and Operational Notes

- Question extraction currently uses only the first extracted question from Gemini output.
- The upload flow in the frontend is centered on PDFs, even though the backend also accepts PNG and JPEG input.
- Auth is currently header-based and does not yet use a full authentication provider or session system.
- PostgreSQL schema setup is automatic in application code; there is no migration framework yet.
- OpenAPI docs are intentionally disabled in production mode.
- Some supported settings exist in backend code but are not yet fully documented in `.env.example`.
- Some frontend flows are scaffolded for future product directions beyond the currently wired live workflow.
- AI output quality depends on Gemini responses and on the availability of strong expected-answer data.

## Related Documentation

- `docs/architecture.md`
- `docs/api.md`
- `docs/development.md`
- `docs/deployment.md`
- `docs/prompts/extraction.md`

## Contributing

See `CONTRIBUTING.md` for workflow expectations and repository conventions.

## License

This project is licensed under the MIT License. See `LICENSE`.
