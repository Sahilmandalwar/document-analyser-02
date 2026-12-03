# KnowBase AI — Personal Knowledge Assistant

KnowBase AI is a full-stack Retrieval-Augmented Generation (RAG) application that enables authenticated users to upload their own PDF and TXT documents and ask natural-language questions grounded strictly in their personal knowledge base, complete with verified page-level source citations and persistent conversation history.

## Features

- **Secure Authentication**: Registration and login with `bcrypt` password hashing, JWT tokens stored in HTTP-only cookies, and strict user ownership isolation across all endpoints.
- **Document Management**: Upload PDF and TXT files (up to 10 MB), automatic page-by-page text extraction (`PyMuPDF` for PDFs, UTF-8 decoding for TXT), status tracking (`PROCESSING`, `READY`, `FAILED`), and safe deletion across MongoDB, ChromaDB, and local file storage.
- **Custom RAG Pipeline**:
  - Character-based overlapping chunking (`800` chars, `120` overlap) preserving page-level provenance.
  - Local 384-dimensional embeddings via `sentence-transformers/all-MiniLM-L6-v2` loaded once at startup.
  - Persistent vector storage in `ChromaDB` (`knowbase_chunks` collection with cosine distance).
  - Relevance distance gating to prevent hallucinated answers when uploaded documents do not contain relevant context.
  - Grounded answer generation via the official `google-genai` Python SDK.
- **Conversational Interface**: Multi-conversation management, persistent chat history in MongoDB, document scope filtering (single, multiple, or all `READY` documents), and expandable source citation cards showing filename, page number, vector distance, and retrieved chunk text.

## Technology Stack

### Frontend
- React 19 + TypeScript + Vite
- Tailwind CSS v4
- React Router DOM
- Axios (`withCredentials: true`)
- TanStack Query
- Lucide React icons

### Backend
- Python 3.11+ & FastAPI
- Pydantic & Pydantic Settings
- PyMongo (MongoDB / MongoDB Atlas)
- PyMuPDF (`fitz`) for PDF extraction
- Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`)
- ChromaDB (persistent local vector store)
- Google Gen AI SDK (`google-genai`)
- PyJWT & bcrypt

## Architecture & RAG Workflow

1. **Ingestion (`POST /api/v1/documents/upload`)**:
   - Validates extension (`.pdf`, `.txt`), content integrity, and size (`<= 10 MB`).
   - Saves the file with a unique server-side filename in `storage/uploads/`.
   - Extracts text page by page, cleans whitespace, and splits into overlapping chunks with `document_id`, `user_id`, `filename`, `page_number`, and `chunk_index` metadata.
   - Encodes chunks with `all-MiniLM-L6-v2` and upserts vectors into persistent ChromaDB.
   - Stores document metadata in MongoDB (`documents` collection).

2. **Retrieval & Generation (`POST /api/v1/chat/ask`)**:
   - Validates user authentication and ownership of any selected `document_ids`.
   - Embeds the user's question with the exact same `all-MiniLM-L6-v2` model.
   - Queries ChromaDB (`top_k = 4`, cosine distance) filtered strictly by `user_id` (and `document_ids` if provided).
   - Filters results by `RELEVANCE_DISTANCE_THRESHOLD`. If no sufficiently relevant chunks are found, returns a controlled no-context response without calling Gemini.
   - Constructs the grounded RAG prompt and calls Gemini via `google-genai`.
   - Persists user and assistant messages (with verified source citations) in MongoDB.

## Project Folder Structure

```text
document-analyser/
├── backend/
│   ├── app/
│   │   ├── api/            # Thin FastAPI route handlers (auth, documents, chat)
│   │   ├── core/           # Security (JWT/bcrypt) & centralized exception handlers
│   │   ├── db/             # MongoDB & persistent ChromaDB clients
│   │   ├── models/         # MongoDB document builders & serializers
│   │   ├── rag/            # Chunker, grounded prompts, and RAG pipeline
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Business logic (auth, ingestion, embedding, retrieval, gemini, chat)
│   │   ├── utils/          # File validation & ID generation
│   │   ├── config.py       # Pydantic Settings
│   │   ├── dependencies.py # Auth cookie dependency
│   │   └── main.py         # FastAPI app factory & lifespan
│   ├── storage/
│   │   ├── chroma/         # Persistent ChromaDB data
│   │   └── uploads/        # Uploaded document files
│   ├── tests/
│   │   └── test_knowbase_e2e.py
│   ├── .env.example
│   ├── .gitignore
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Logo, DocumentUploadZone, DocumentCard, SourceCitationCard, ProtectedRoute
│   │   ├── contexts/       # AuthContext
│   │   ├── hooks/          # TanStack Query hooks
│   │   ├── layouts/        # AppLayout with responsive sidebar
│   │   ├── pages/          # LoginPage, RegisterPage, DashboardPage, DocumentsPage, ChatPage
│   │   ├── services/       # Axios client & typed API endpoints
│   │   ├── types/          # TypeScript interfaces
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   └── package.json
├── .gitignore
└── README.md
```

## Setup & Installation

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` with your MongoDB Atlas connection string, Gemini API key, and a strong `JWT_SECRET`:

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/
MONGODB_DATABASE=knowbase
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-4-hydrogen
JWT_SECRET=replace_with_a_long_random_secret
FRONTEND_ORIGIN=http://localhost:5173
```

Run the backend server:

```bash
uvicorn app.main:app --reload --port 8000
```

Interactive Swagger/OpenAPI docs will be available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The frontend runs at `http://localhost:5173`.

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` — Create a new user account
- `POST /api/v1/auth/login` — Authenticate and set HTTP-only JWT cookie
- `POST /api/v1/auth/logout` — Clear authentication cookie
- `GET /api/v1/auth/me` — Get current authenticated user profile

### Documents
- `POST /api/v1/documents/upload` — Upload & ingest PDF/TXT document (`multipart/form-data`)
- `GET /api/v1/documents` — List authenticated user's documents
- `GET /api/v1/documents/{document_id}` — Get document metadata
- `DELETE /api/v1/documents/{document_id}` — Delete document metadata, ChromaDB vectors, and stored file

### Chat & Conversations
- `POST /api/v1/chat/ask` — Ask a question grounded in user documents
- `GET /api/v1/chat/conversations` — List user's conversations
- `GET /api/v1/chat/conversations/{conversation_id}` — Get conversation details and messages
- `DELETE /api/v1/chat/conversations/{conversation_id}` — Delete conversation and its messages

### Health
- `GET /api/v1/health` — Check API and MongoDB connectivity

## Security Considerations

- Passwords are hashed with `bcrypt` (12 rounds) and never returned in API responses.
- JWTs are stored in `HttpOnly` cookies (`SameSite=lax`, configurable `Secure` flag for HTTPS in production).
- User IDs are derived exclusively from the verified JWT token—never from client request bodies.
- Every document, conversation, and ChromaDB vector query enforces `user_id` isolation.
- Uploaded filenames are sanitized to prevent path traversal, and files are stored under generated UUID names.
- Gemini API keys remain strictly on the backend.

## Known Limitations

- **No OCR / Scanned PDFs**: Only PDFs with extractable text layers are supported; image-only PDFs return a validation error.
- **Single-Node Local Storage**: Uploaded files and ChromaDB vectors are stored on the local filesystem (`backend/storage/`).
- **No Streaming Responses**: Answers are returned as complete JSON responses after Gemini completes generation.

## Future Improvements

- Streaming SSE responses for real-time token rendering in chat.
- Support for additional document formats (DOCX, Markdown).
- Optional OCR pipeline for scanned PDFs.
- Background task queue for very large document ingestion.
