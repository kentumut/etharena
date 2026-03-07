# Architecture

## System Overview

ETH Arena is a multi-service application for AI-assisted exam preparation.

## Services

### Frontend

- Built with Next.js App Router
- Provides the landing page and dashboard experience
- Handles PDF upload and user interaction flows

### Backend

- Built with FastAPI
- Exposes question generation, hinting, feedback, answer submission, and search endpoints
- Connects to Qdrant, PostgreSQL, and Gemini

### PostgreSQL

- Stores user answer submissions
- Used as the transactional persistence layer

### Qdrant

- Stores embedded question vectors and metadata
- Supports semantic retrieval for similar questions

### Gemini

- Extracts questions from uploaded content
- Generates hints and feedback
- Produces similar questions when retrieval is insufficient

## Data Flow

1. The frontend uploads a PDF or image selection to the backend.
2. The backend extracts or generates question data with Gemini.
3. The backend queries Qdrant for semantically similar questions.
4. The user submits an answer through the frontend.
5. The backend stores submissions in PostgreSQL and may evaluate them with AI.

## Repository Design

- `backend/` contains the API service
- `frontend/` contains the web client
- `docs/` contains operational and architectural documentation
- `scripts/` contains deployment and data-maintenance utilities
