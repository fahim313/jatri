# Jatri — AI-Powered Migration Assistant for Bangladesh

Jatri is an AI-powered multilingual migration assistant designed to help Bangladeshi migrant workers access reliable information about recruiting agencies, overseas job opportunities, and migration-related rules and documents.

Users can interact with Jatri in Bangla, Banglish, or English through a conversational AI interface instead of searching across multiple websites and documents.

---

## Live Links

| Resource | Link |
|---|---|
| Live Application | https://jatri-psi.vercel.app |
| Backend API | https://jatri-api.onrender.com |
| Swagger Documentation | https://jatri-api.onrender.com/docs |
| GitHub Repository | https://github.com/fahim313/jatri |
| Project Demo Video | [Add Google Drive Video Link] |

---

## Problem Statement

Bangladeshi migrant workers often need to collect information from multiple sources before making migration-related decisions.

Some common challenges include:

- Finding and verifying recruiting agency information.
- Discovering available overseas job opportunities.
- Understanding migration rules, requirements, and necessary documents.
- Accessing information written in complex or unfamiliar language.
- Navigating multiple websites and government documents to find relevant answers.

Jatri aims to make this information easier to access through a unified conversational interface.

## Proposed Solution

Jatri provides a centralized AI-powered platform where users can:

1. Search for recruiting agencies and review their available information.
2. Explore published overseas job offers.
3. Ask migration-related questions and receive answers grounded in uploaded reference documents.
4. Interact with an AI assistant in Bangla, Banglish, or English.

Administrators can manage agency records, job offers, and migration documents through a dedicated dashboard.

---

## Core Features

### User Features

- User registration and login.
- User dashboard.
- AI-powered conversational assistant.
- Multilingual interaction: Bangla, Banglish, and English.
- Recruiting agency search.
- Published job offer search.
- Migration-related question answering using RAG.
- Conversation-based interaction.

### Admin Features

- Admin authentication and role-based access.
- Admin dashboard.
- Agency management.
- Job offer management.
- Migration document management.
- Document processing for the RAG knowledge base.

### AI Features

- LangGraph-based AI agent.
- Question routing.
- Database-backed agency verification tool.
- Database-backed job search tool.
- Retrieval-Augmented Generation (RAG).
- Vector similarity search using pgvector.
- MCP server integration.

---

## System Architecture

The following diagram illustrates the major components and their interactions.

```mermaid
flowchart TB
    USER["User"]
    ADMIN["Admin"]

    subgraph FRONTEND["Frontend - Vercel"]
        REACT["React + Vite"]
        USER_DASH["User Dashboard"]
        ADMIN_DASH["Admin Dashboard"]
        CHAT["AI Chat Interface"]
    end

    subgraph BACKEND["Backend - Render"]
        API["FastAPI - /api/v1"]
        CORE["Core: Config, JWT, Dependencies"]
        AUTH["Auth Module"]
        AGENCY["Agency Module"]
        JOB["Job Module"]
        DOC["Document Module"]
        CHAT_MODULE["Chat Module"]
        AGENT["LangGraph Agent"]
        RAG["RAG Service"]
        MCP["MCP Server"]
    end

    subgraph DATABASE["Supabase"]
        PG[("PostgreSQL")]
        VECTOR[("pgvector")]
    end

    subgraph AI["External AI Services"]
        GROQ["Groq LLM"]
        GEMINI["Gemini Embedding API"]
    end

    USER --> REACT
    ADMIN --> REACT

    REACT --> USER_DASH
    REACT --> ADMIN_DASH
    USER_DASH --> CHAT

    USER_DASH --> API
    ADMIN_DASH --> API
    CHAT --> API

    API --> CORE
    API --> AUTH
    API --> AGENCY
    API --> JOB
    API --> DOC
    API --> CHAT_MODULE
    API --> MCP

    AUTH --> PG
    AGENCY --> PG
    JOB --> PG
    DOC --> PG
    CHAT_MODULE --> PG

    CHAT_MODULE --> AGENT
    AGENT <--> GROQ
    AGENT --> AGENCY
    AGENT --> JOB
    AGENT --> RAG

    DOC --> GEMINI
    DOC --> PG
    RAG --> PG
    RAG --> GROQ

    PG --- VECTOR

    MCP --> AGENCY
    MCP --> JOB
```

---

## AI Workflow

Jatri routes user questions to the appropriate information source based on the question category.

```mermaid
flowchart TD
    Q["User Question"] --> ROUTE["Question Routing"]

    ROUTE -->|"Agency Question"| AT["Verify Agency Tool"]
    ROUTE -->|"Job Question"| JT["Search Jobs Tool"]
    ROUTE -->|"Migration Question"| RAG["RAG Service"]
    ROUTE -->|"General Question"| LLM["Groq LLM"]

    AT --> DB[("PostgreSQL")]
    JT --> DB
    RAG --> VECTOR[("pgvector")]

    DB --> RESULT["Retrieved Information"]
    VECTOR --> RESULT

    RESULT --> RESPONSE["Generate Response"]
    LLM --> RESPONSE
    RESPONSE --> USER["User"]
```

### RAG Document Processing

**Document ingestion:**

```text
PDF Document
     |
     v
PDF Text Extraction
     |
     v
Text Chunking
     |
     v
Gemini Embedding API
     |
     v
PostgreSQL + pgvector
```

**Question answering:**

```text
User Question
     |
     v
Generate Query Embedding
     |
     v
Vector Similarity Search
     |
     v
Retrieve Relevant Chunks
     |
     v
Groq LLM
     |
     v
Context-Based Answer
```

---

## Database Overview

Jatri uses PostgreSQL for structured application data and pgvector for storing document embeddings.

The database consists of seven entities:

- **Users:** Stores user account information, authentication credentials, and roles.
- **Agencies:** Stores recruiting agency information, license details, and verification records.
- **Job Offers:** Stores overseas job information, salary, requirements, vacancies, and application deadlines.
- **Documents:** Stores migration-related documents, source information, review status, and file metadata.
- **Document Chunks:** Stores extracted document chunks, page information, full-text search vectors, and vector embeddings.
- **Conversations:** Stores user chat conversations and conversation metadata.
- **Messages:** Stores individual messages, including their roles, content, and additional response data.

The database schema is managed using SQLAlchemy ORM and Alembic migrations.

### Database ER Diagram

The following diagram illustrates the database entities, primary keys, foreign keys, and relationships.

```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
    }

    AGENCIES {
        int id PK
        string name
        string rl_number UK
        int managed_by FK
    }

    JOB_OFFERS {
        int id PK
        string country
        string job_title
        string salary
        int managed_by FK
    }

    CONVERSATIONS {
        int id PK
        int user_id FK
        string title
    }

    MESSAGES {
        int id PK
        int conversation_id FK
        string role
        text content
        json extras
    }

    DOCUMENTS {
        int id PK
        string title
        string status
        int managed_by FK
        int reviewed_by FK
    }

    DOCUMENT_CHUNKS {
        int id PK
        int document_id FK
        text content
        int page_number
        int chunk_index
        vector embedding
    }

    USERS ||--o{ AGENCIES : manages
    USERS ||--o{ JOB_OFFERS : manages
    USERS ||--o{ CONVERSATIONS : owns
    USERS ||--o{ DOCUMENTS : manages
    USERS |o--o{ DOCUMENTS : reviews
    CONVERSATIONS ||--o{ MESSAGES : contains
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : contains
```

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL, Supabase |
| ORM | SQLAlchemy |
| Database Migration | Alembic |
| Authentication | JWT, Password Hashing |
| AI Agent | LangGraph |
| LLM Provider | Groq |
| Embedding Model | Google Gemini `gemini-embedding-001` |
| Vector Search | pgvector |
| AI Integration | LangChain, MCP |
| Containerization | Docker, Docker Compose |
| Package Management | uv |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |

---

## Project Structure

```text
jatri/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── db/
│   │   ├── integrations/
│   │   ├── modules/
│   │   │   ├── auth/
│   │   │   ├── agencies/
│   │   │   ├── jobs/
│   │   │   ├── documents/
│   │   │   └── chat/
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── scripts/
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.13+
- uv
- Docker Desktop
- Git
- Node.js and npm
- PostgreSQL with pgvector support, or a configured Supabase database
- Groq API key
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/fahim313/jatri.git
cd jatri
```

### 2. Configure Environment Variables

Navigate to the backend directory:

```powershell
cd backend
Copy-Item .env.example .env
```

Configure the required values in `backend/.env`.

Important configuration categories include:

- Application settings.
- Database connection.
- JWT secret and token expiry.
- Admin seed email.
- Groq API credentials and model configuration.
- Gemini API credentials and embedding configuration.

Never commit `.env` files or API credentials to Git.

### 3. Start the Backend Services

Return to the project root:

```bash
cd ..
docker compose up --build -d
```

This starts the services configured in Docker Compose.

### 4. Run Database Migrations

Navigate back to the backend directory:

```bash
cd backend
uv run python -m alembic upgrade head
```

### 5. Start the Backend API

If the API is not already running through Docker Compose, start it using the project's local development command.

API documentation:

```text
http://localhost:8001/docs
```

### 6. Start the Frontend

Navigate to the frontend directory:

```bash
cd ../frontend
npm install
npm run dev
```

Configure the frontend API base URL in the frontend environment file:

```env
VITE_API_BASE_URL=http://localhost:8001/api/v1
```

The frontend and backend ports should match the local configuration.

---

## API Documentation

Interactive API documentation is available through Swagger UI.

**Live Swagger:** https://jatri-api.onrender.com/docs

The API is organized under the `/api/v1` prefix.

| Module | Responsibility |
|---|---|
| Auth | Registration, login, and authentication |
| Agencies | Agency records and search |
| Jobs | Job offer management and search |
| Documents | Migration document management and processing |
| Chat | Conversational AI assistant |

Use Swagger UI to inspect the implemented routes, request schemas, response schemas, and authentication requirements.

### Example: Chat Request

```http
POST /api/v1/chat/
Content-Type: application/json
Authorization: Bearer YOUR_ACCESS_TOKEN
```

```json
{
  "content": "How can I verify a recruiting agency?",
  "conversation_id": null
}
```

---

## Authentication and Authorization

Jatri uses JWT-based authentication.

- User registration stores a hashed password.
- Login verifies the supplied credentials.
- Successful login returns a JWT access token.
- Protected API endpoints validate the token.
- Role-based dependencies restrict administrator-only operations.

Jatri supports two roles:

- `user`
- `admin`

### Demo Admin Credentials

For project evaluation and testing purposes, the following administrator account is provided so that instructors and evaluators can explore the Admin Dashboard.

| Field | Value |
|---|---|
| Email | `admin@jatri.com` |
| Password | `admin123` |
| Role | `admin` |

**Login Instructions:**

1. Open the [Jatri Live Application](https://jatri-psi.vercel.app).
2. Log in using the demo admin credentials above.
3. Open the Admin Dashboard.
4. Explore the available management features:
   - Agency Management
   - Job Offer Management
   - Migration Document Management

> **Note:** This account is intended for educational project evaluation. It should only contain demo data and must not be used to access sensitive production information.

---

## MCP Integration

Jatri includes an MCP server integration.

The MCP implementation exposes the project's supported tools, resources, and prompts through its configured transports:

- HTTP: `/mcp`
- stdio

These interfaces allow compatible MCP clients to interact with supported Jatri capabilities.

---

## Deployment

Jatri is deployed using the following services:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| Database | Supabase PostgreSQL |
| Vector Storage | Supabase pgvector |
| LLM | Groq API |
| Embeddings | Google Gemini API |

### Production URLs

- Frontend: https://jatri-psi.vercel.app
- Backend: https://jatri-api.onrender.com
- Swagger: https://jatri-api.onrender.com/docs

---

## Target Users

Jatri is designed primarily for:

- Bangladeshi migrant workers.
- People planning to work abroad.
- Individuals researching recruiting agencies.
- Job seekers looking for overseas employment information.
- Users who need accessible migration-related information.

## Potential Business Model

Jatri could be developed into a service for organizations working with migrant workers.

Potential business models include:

- Institutional subscriptions for migration support organizations.
- Customized information portals for relevant organizations.
- Managed knowledge-base and document services.
- Partnerships with organizations providing migrant-worker support.

These are potential business models, not currently implemented payment features.

---

## Limitations and Disclaimer

- Agency information depends on the available stored records and their sources.
- Job information depends on the published records maintained in Jatri.
- RAG responses depend on the quality and coverage of uploaded documents.
- AI-generated responses may contain errors or incomplete information.
- Jatri does not replace official government verification or professional legal advice.

Users should verify important migration decisions with the relevant official authorities.

---

## Project Demo

A demonstration video covering the system architecture, major data flows, authentication, AI agent, RAG, MCP, and live application will be available here:

**[Add Google Drive Demo Video Link]**

---

## Author

**Fahim Sahriar**

GitHub: https://github.com/fahim313

---

## License

Add the project's selected license here if the repository includes one.