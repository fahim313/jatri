# Jatri — AI-Powered Migration Assistant for Bangladesh

Jatri is an AI-powered multilingual migration assistant designed to help Bangladeshi migrant workers access information about recruiting agencies, overseas job opportunities, and migration-related rules and documents.

Instead of searching across multiple websites and documents, users can interact with Jatri through a conversational AI interface in **Bangla, Banglish, or English**.

Jatri combines AI agents, Retrieval-Augmented Generation (RAG), database-backed tools, and the Model Context Protocol (MCP) to make migration-related information easier to access.

---

## Live Links

| Resource | Link |
|---|---|
| Live Application | [Jatri](https://jatri-psi.vercel.app) |
| Backend API | [FastAPI Backend](https://jatri-api.onrender.com) |
| API Documentation | [Swagger UI](https://jatri-api.onrender.com/docs) |
| MCP Server | [MCP HTTP Endpoint](https://jatri-mcp.onrender.com/mcp) |
| GitHub Repository | [fahim313/jatri](https://github.com/fahim313/jatri) |
| Project Demo | [Watch Demo Video](https://drive.google.com/file/d/1pWaWLhEAGvXgq86rPu10K41omWNGJUCp/view?usp=sharing) |

> **Note:** The backend and MCP server run on Render's free tier. After a period of inactivity, the first request may take some time because the services need to wake up.

---

## Problem Statement

Bangladeshi migrant workers often need to collect information from multiple sources before making migration-related decisions.

Some common challenges include:

- Finding and checking recruiting agency information.
- Discovering overseas job opportunities.
- Understanding migration rules, requirements, and necessary documents.
- Accessing information written in complex or unfamiliar language.
- Navigating multiple websites and government documents to find relevant answers.

Jatri aims to simplify this process by bringing essential migration-related information into a single conversational platform.

## Proposed Solution

Jatri provides a centralized AI-powered platform where users can:

1. Search for recruiting agencies and review their available information.
2. Explore published overseas job offers.
3. Ask migration-related questions and receive answers based on approved reference documents.
4. Communicate with an AI assistant in Bangla, Banglish, or English.

Administrators can manage agency records, job offers, and migration documents through a dedicated dashboard.

---

## Core Features

### User Features

- User registration and login.
- Personalized user dashboard.
- AI-powered chat assistant with saved conversation history.
- Multilingual interaction in Bangla, Banglish, and English.
- Recruiting agency search.
- Published overseas job search.
- Migration-related question answering using RAG.
- Document references displayed with relevant answers.

### Admin Features

- Admin authentication and role-based access.
- Dedicated admin dashboard.
- Agency management: create, list, search, update, and delete.
- Job offer management: create, list, filter, update, publish, unpublish, expire, and delete.
- Migration document management: PDF upload, review, approval, rejection with a reason, and deletion.
- Automatic document processing for the RAG knowledge base.

### AI Features

- **Question Router:** Uses a separate LLM call to classify questions into migration, agency, job, and general categories.
- **LangGraph Agent:** Builds an agent for the selected question categories and available capabilities.
- **Agency Verification Tool:** Checks agency records using an RL number or agency name.
- **Job Search Tool:** Searches published overseas job offers.
- **Retrieval-Augmented Generation (RAG):** Retrieves relevant information from approved migration documents.
- **Hybrid Search:** Combines pgvector similarity search and PostgreSQL full-text search.
- **Reciprocal Rank Fusion (RRF):** Combines search results and selects the most relevant document chunks.
- **Grounded Responses:** For migration questions, the assistant uses retrieved document context and reports when relevant information is unavailable.
- **MCP Integration:** Exposes the same database-backed tools through an MCP server, along with a resource and a prompt.

### Platform Features

- JWT-based authentication.
- Argon2 password hashing.
- Role-based authorization.
- Redis-backed rate limiting.
- Centralized error handling.
- Consistent API response status codes.
- Safe handling of LLM and embedding provider failures.
- Docker-based local development and deployment.

---

## System Architecture

The following diagram illustrates Jatri's major components and how they interact.

The MCP server runs as a separate service on Render and as a separate Docker Compose service locally. It reuses the same agent tools, services, and database as the backend API.

```mermaid
flowchart TB
    USER["User"]
    ADMIN["Admin"]
    MCPCLIENT["MCP Client<br/>(MCP Inspector, Claude Desktop, etc.)"]

    subgraph FRONTEND["Frontend - Vercel"]
        REACT["React + Vite"]
        USER_DASH["User Dashboard"]
        ADMIN_DASH["Admin Dashboard"]
        CHAT["AI Chat Interface"]
    end

    subgraph BACKEND["Backend API - Render"]
        API["FastAPI - /api/v1"]
        CORE["Core: Config, JWT, Dependencies,<br/>Error Handlers, Rate Limiter"]
        AUTH["Auth Module"]
        AGENCY["Agency Module"]
        JOB["Job Module"]
        DOC["Document Module"]
        CHAT_MODULE["Chat Module"]
        ROUTER["Question Router"]
        AGENT["LangGraph Agent"]
        RAG["RAG Service<br/>(Hybrid Search)"]
    end

    subgraph MCPSERVICE["MCP Server - separate process, port 8765"]
        MCP["MCP Server<br/>3 tools, 1 resource, 1 prompt<br/>HTTP /mcp and stdio"]
    end

    REDIS[("Redis<br/>Rate limiting")]

    subgraph DATABASE["Supabase"]
        PG[("PostgreSQL")]
        VECTOR[("pgvector")]
    end

    subgraph AI["External AI Services"]
        GROQ["Groq LLM"]
        JINA["Jina Embedding API"]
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
    CORE --> REDIS

    AUTH --> PG
    AGENCY --> PG
    JOB --> PG
    DOC --> PG
    CHAT_MODULE --> PG

    CHAT_MODULE --> ROUTER
    CHAT_MODULE --> AGENT
    ROUTER <--> GROQ
    AGENT <--> GROQ
    AGENT --> AGENCY
    AGENT --> JOB
    AGENT --> RAG

    DOC --> JINA
    RAG --> JINA
    RAG --> PG

    PG --- VECTOR

    MCPCLIENT --> MCP
    MCP --> AGENCY
    MCP --> JOB
    MCP --> RAG
```

---

## AI Workflow

For every chat message, Jatri loads the last six messages from the conversation to provide context.

The question router classifies the user's question. For migration-related questions, Jatri performs document retrieval before passing the context to the LangGraph agent.

The agent decides whether a database-backed tool is needed. If a tool is called, its result is returned to the agent, which can decide whether another tool call is necessary. When no further tool call is requested, the agent's response becomes the final answer.

```mermaid
flowchart TD
    Q["User Question"] --> H["Load Last 6 Messages"]
    H --> R["Question Router"]
    R --> M{"Migration question?"}

    M -->|"Yes"| S["Search Approved Documents<br/>(Hybrid Search)"]
    M -->|"No"| A
    S --> A["Groq LLM Agent"]

    A --> T{"Needs a tool?"}
    T -->|"Yes"| TOOL["Agency / Job Tool"]
    TOOL --> DB[("PostgreSQL")]
    TOOL -->|"result"| A

    T -->|"No"| ANS["LLM writes the Final Answer"]
    ANS --> SAVE["Save Messages & References"]
    SAVE --> U["Response to User"]
``` 

### Question Categories

| Category | How Jatri Handles It |
|---|---|
| Migration | Searches approved migration documents using hybrid search. The LLM answers using retrieved context and reports when relevant information is unavailable. |
| Agency | The agent can call `verify_agency` to search by RL number or agency name. Results include available license status, expiry information, and data freshness. |
| Job | The agent can call `search_jobs` to search published job offers by keyword and country. |
| General | The agent responds directly without using agency or job tools. |

A question can belong to multiple categories. For example, a question about an agency's legal requirements may require both agency information and migration-document retrieval.

### RAG Document Processing

#### 1. Document Ingestion

When an administrator uploads a PDF through the Admin Dashboard, Jatri processes it through the following pipeline:

```text
Admin PDF Upload
       |
       v
PDF Text Extraction (pypdf)
       |
       v
Text Chunking
       |
       v
Jina Embedding API
       |
       v
PostgreSQL + pgvector
       |
       v
Document Status: Pending
       |
       v
Admin Review
       |
       +-------> Approved
       |
       +-------> Rejected
```

Only chunks belonging to **Approved** documents are used for migration-related question answering.

#### 2. Question Answering

When a user asks a migration-related question, Jatri performs hybrid retrieval:

```text
User Question
       |
       v
Generate Query Embedding (Jina)
       |
       +-----------------------------+
       |                             |
       v                             v
Vector Similarity Search      Full-Text Search
(pgvector)                    (PostgreSQL tsvector)
       |                             |
       +--------------+--------------+
                      |
                      v
          Reciprocal Rank Fusion
                      |
                      v
             Top 5 Chunks
                      |
                      v
              Context Builder
                      |
                      v
                 Groq LLM
                      |
                      v
           Context-Grounded Answer
```

The assistant uses the retrieved document context to answer migration questions. If no relevant information is found, it reports that the available documents do not contain a suitable answer.

---

## Data Flows

| Process | Data Flow |
|---|---|
| API | Client → Controller → Dependencies → Service → Repository → PostgreSQL → Pydantic Response |
| Chat | Chat Controller → Chat Service → Question Router → LangGraph Agent → Groq → Tools (if needed) → Final Answer |
| RAG Ingestion | PDF Upload → Text Extraction → Chunking → Embedding → PostgreSQL + pgvector → Admin Approval |
| RAG Retrieval | Question → Query Embedding → Hybrid Search → Context Builder → LLM Answer |
| MCP | MCP Client → HTTP `/mcp` or stdio → Tool / Resource / Prompt → Shared Services and Tools → Database |
| Authentication | Registration → Argon2 Hashing → Login → JWT Issuance → Token Validation on Protected Requests |

---

## Database Overview

Jatri uses PostgreSQL for structured application data and pgvector for storing document embeddings.

The database contains seven main entities:

| Entity | Description |
|---|---|
| Users | User account information, authentication credentials, and roles. |
| Agencies | Recruiting agency information, license details, and verification records. |
| Job Offers | Overseas job information, salary, requirements, vacancies, and application deadlines. |
| Documents | Migration documents, source information, review status, and file metadata. |
| Document Chunks | Extracted document text, page information, chunk indexes, full-text search vectors, and embeddings. |
| Conversations | User chat conversations and conversation metadata. |
| Messages | Individual messages, including roles, content, and additional response data such as sources, jobs, and agencies. |

The database schema is managed using SQLAlchemy ORM and Alembic migrations.

### Database ER Diagram

The following diagram shows the main database entities, primary keys, foreign keys, and relationships. Only key columns are included.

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
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python 3.13, FastAPI |
| Database | PostgreSQL, Supabase |
| ORM | SQLAlchemy (Async) |
| Database Migrations | Alembic |
| Authentication | JWT, Argon2 |
| AI Agent Framework | LangGraph |
| LLM Provider | Groq |
| Embedding Model | Jina AI `jina-embeddings-v3` (768 dimensions) |
| Vector Search | pgvector |
| Keyword Search | PostgreSQL Full-Text Search (`tsvector`) |
| PDF Processing | pypdf |
| Rate Limiting | Redis |
| AI Integration | LangChain, MCP |
| Containerization | Docker, Docker Compose |
| Package Management | uv |
| Frontend Deployment | Vercel |
| Backend and MCP Deployment | Render |

---

## Project Structure

```text
jatri/
│
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph agent and tools
│   │   ├── api/             # API v1 router
│   │   ├── core/            # Config, security, errors, rate limiting
│   │   ├── db/              # Database session and base models
│   │   ├── integrations/    # Groq LLM and Jina embedding clients
│   │   ├── mcp/             # MCP server, tools, resource, and prompt
│   │   ├── modules/
│   │   │   ├── auth/
│   │   │   ├── agencies/
│   │   │   ├── jobs/
│   │   │   ├── documents/
│   │   │   └── chat/
│   │   ├── rag/             # Retrieval and context building
│   │   └── main.py
│   │
│   ├── alembic/             # Database migrations
│   ├── scripts/             # Admin creation and seed scripts
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   ├── nginx.conf
│   ├── Dockerfile
│   └── package.json
│
├── .env.example
├── docker-compose.yml
└── README.md
```

Each feature module under `backend/app/modules/` follows a layered structure:

- **Controllers:** Handle HTTP requests and responses.
- **Services:** Contain business logic.
- **Repositories:** Handle database queries.
- **Schemas:** Define request and response validation.
- **Models:** Define database entities.
- **Dependencies:** Provide reusable dependencies.

---

## Getting Started

Follow these steps to run Jatri locally.

### Prerequisites

- Python 3.13+
- uv
- Docker Desktop
- Git
- Node.js and npm (only if running the frontend without Docker)
- Groq API key
- Jina AI API key

Docker Compose provides the local PostgreSQL database with pgvector and Redis services. You can also configure the backend to use a Supabase PostgreSQL database.

### 1. Clone the Repository

```bash
git clone https://github.com/fahim313/jatri.git
cd jatri
```

### 2. Configure Environment Variables

Create a `.env` file in the project root, next to `docker-compose.yml`.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Update the values in `.env`:

| Variable | Description |
|---|---|
| `APP_NAME`, `APP_ENV`, `API_V1_PREFIX` | Application configuration |
| `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_HOST`, `DB_PORT` | PostgreSQL connection settings |
| `REDIS_URL` | Redis connection used for rate limiting |
| `SECRET_KEY` | Secret used to sign JWT tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT access token lifetime (default: 30 minutes) |
| `SEED_ADMIN_EMAIL` | Email address allowed to become the admin account |
| `GROQ_API_KEY` | Groq API key |
| `GROQ_ROUTER_MODEL`, `GROQ_MODEL` | Router and answer model configuration |
| `JINA_API_KEY` | Jina AI API key |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Embedding configuration (`jina-embeddings-v3`, `768`) |

> **Security:** Never commit your `.env` file, database credentials, JWT secret, or API keys to Git. The backend requires the necessary secrets to start.

### 3. Start the Services

```bash
docker compose up --build -d
```

The following services will be available:

| Service | Local URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8101 |
| Swagger UI | http://localhost:8101/docs |
| MCP Server | http://localhost:8765/mcp |
| PostgreSQL + pgvector | `localhost:5433` |

Docker Compose starts PostgreSQL, Redis, the backend API, the MCP server, and the frontend.

Jina AI provides embeddings through its external API, so a separate embedding container is not required.

### 4. Run Database Migrations

```bash
cd backend
uv sync
uv run python -m alembic upgrade head
```

### 5. Create the Admin Account

The admin email must match the `SEED_ADMIN_EMAIL` value configured in the root `.env` file.

```bash
uv run python -m scripts.create_admin
```

### 6. Seed Demo Data

Run the following commands to add sample agency and job records:

```bash
uv run python -m scripts.seed_agencies
uv run python -m scripts.seed_jobs
```

### 7. Add Migration Documents to the RAG Knowledge Base

1. Log in using an admin account.
2. Open **Documents** in the Admin Dashboard.
3. Upload a migration-related PDF.
4. Jatri extracts the text, splits it into chunks, generates embeddings, and stores them in pgvector.
5. Review the uploaded document and approve it.

Only approved documents are used by the RAG system.

The same process is available through the API:

- `POST /api/v1/documents/`
- `PATCH /api/v1/documents/{id}/review`

### 8. Run the Frontend Separately (Optional)

If you are not using Docker to run the frontend:

```bash
cd frontend
npm install
npm run dev
```

Configure the frontend API base URL in its environment file:

```env
VITE_API_BASE_URL=http://localhost:8101/api/v1
```

When using Docker Compose, the frontend is already available at [http://localhost:3000](http://localhost:3000).

---

## API Documentation

Interactive API documentation is available through Swagger UI.

**Live Swagger:** [https://jatri-api.onrender.com/docs](https://jatri-api.onrender.com/docs)

All API endpoints use the `/api/v1` prefix.

### Authentication

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Register a new user (`201`) |
| POST | `/auth/login` | Public | Authenticate and receive a JWT |
| GET | `/auth/me` | Logged in | Get the current user and role |

### Agencies

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/agencies/` | Admin | Create an agency (`201`) |
| GET | `/agencies/?search=` | Public | List and search agencies |
| GET | `/agencies/{id}` | Public | Get an agency |
| PATCH | `/agencies/{id}` | Admin | Update an agency |
| DELETE | `/agencies/{id}` | Admin | Delete an agency (`204`) |

### Jobs

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/public/jobs/?search=&country=` | Public | List published jobs |
| GET | `/public/jobs/{id}` | Public | Get a published job |
| POST | `/jobs/` | Admin | Create a job offer (`201`) |
| GET | `/jobs/?search=&country=&status=` | Admin | List jobs, including drafts |
| GET | `/jobs/{id}` | Admin | Get a job |
| PATCH | `/jobs/{id}` | Admin | Update a job |
| PATCH | `/jobs/{id}/publish` | Admin | Publish a job |
| PATCH | `/jobs/{id}/unpublish` | Admin | Move a job back to draft |
| PATCH | `/jobs/{id}/expire` | Admin | Mark a job as expired |
| DELETE | `/jobs/{id}` | Admin | Delete a job (`204`) |

### Documents

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/documents/` | Admin | Upload and process a PDF |
| GET | `/documents/` | Admin | List documents |
| GET | `/documents/{id}` | Admin | Get a document |
| PATCH | `/documents/{id}/review` | Admin | Approve or reject a document |
| DELETE | `/documents/{id}` | Admin | Delete a document |

### Chat

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/chat/` | Logged in | Send a message to the AI assistant |
| GET | `/chat/conversations/` | Logged in | List the user's conversations |
| GET | `/chat/conversations/{id}/messages/` | Logged in | Retrieve conversation messages |
| DELETE | `/chat/conversations/{id}/` | Logged in | Delete a conversation |

### Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| GET | `/health/db` | Database connection check |

### Example API Requests

#### Login

```bash
curl -X POST http://localhost:8101/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@jatri.com", "password": "admin123"}'
```

Example response:

```json
{
  "access_token": "<JWT>",
  "token_type": "bearer"
}
```

#### Create an Agency (Admin)

```bash
curl -X POST http://localhost:8101/api/v1/agencies/ \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Demo Overseas Ltd.",
    "rl_number": "RL1234",
    "license_status": "Active",
    "license_expiry": "2027-12-31"
  }'
```

`license_status` must be one of:

- `Active`
- `Cancelled`
- `Expired`
- `Suspended`

#### Search Agencies

```bash
curl "http://localhost:8101/api/v1/agencies/?search=demo"
```

#### Create a Job Offer (Admin)

```bash
curl -X POST http://localhost:8101/api/v1/jobs/ \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "country": "Qatar",
    "job_title": "Construction Worker",
    "salary": "QAR 1,200 per month",
    "vacancies": 20,
    "application_deadline": "2027-03-01"
  }'
```

#### Send a Chat Message

```bash
curl -X POST http://localhost:8101/api/v1/chat/ \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "How can I verify a recruiting agency?",
    "conversation_id": null
  }'
```

The chat response includes:

- `conversation_id`
- `reply`
- `sources`
- `jobs`
- `agencies`

Use the returned `conversation_id` in subsequent requests to continue the same conversation.

### Error Responses

| Status Code | Meaning |
|---|---|
| `401` | Missing, invalid, or expired token; incorrect login credentials |
| `403` | Insufficient permissions |
| `404` | Resource not found |
| `409` | Duplicate resource, such as an existing email or RL number |
| `422` | Invalid request data |
| `429` | Rate limit exceeded |

Rate-limit responses include a `Retry-After` header indicating when the client can retry.

### Rate Limits

| Action | Limit |
|---|---|
| Login | 5 requests per minute per IP |
| Registration | 3 requests per hour per IP |
| Chat | 10 messages per minute per user |
| Document Upload | 5 uploads per hour per admin |

---

## Authentication and Authorization

Jatri uses JWT-based authentication with Argon2 password hashing.

Authentication flow:

1. During registration, the password is hashed using Argon2.
2. During login, the supplied password is verified against the stored hash.
3. A successful login returns a JWT access token.
4. Protected endpoints validate the token before processing requests.
5. The user's role is retrieved from the database to enforce access restrictions.

Jatri supports two user roles:

| Role | Permissions |
|---|---|
| `user` | Access the user dashboard and AI assistant |
| `admin` | Manage agencies, job offers, and migration documents |

The administrator account can only be created using the email configured in `SEED_ADMIN_EMAIL`. That email cannot be registered through the public registration endpoint.

### Demo Admin Account

For educational evaluation and project demonstration, a demo administrator account may be provided.

| Field | Value |
|---|---|
| Email | `admin@jatri.com` |
| Password | `admin123` |
| Role | `admin` |

**Login Instructions:**

1. Open the [Jatri Live Application](https://jatri-psi.vercel.app/).
2. Log in using the demo credentials, if the demo account is enabled.
3. Open the Admin Dashboard.
4. Explore:
   - Agency Management
   - Job Offer Management
   - Migration Document Management

> **Security Warning:** These are demonstration credentials, not secure production credentials. Do not use them for sensitive data or real administrative operations. Disable or change the demo account credentials before using the application for real users.

---

## MCP Integration

Jatri includes a Model Context Protocol (MCP) server that exposes its migration assistance capabilities to compatible MCP clients.

The MCP server runs as a separate service and reuses the same tools, services, and database as the backend API.

### Available MCP Capabilities

| Type | Name | Description |
|---|---|---|
| Tool | `verify_agency` | Search for a recruiting agency by RL number or name |
| Tool | `search_jobs` | Search published overseas job offers by keyword and country |
| Tool | `search_migrant_documents` | Search approved migration documents using hybrid RAG |
| Resource | `migration_guide` | General migration assistance information (`jatri://migration/guide`) |
| Prompt | `migration_assistance` | Instructions for providing migration-related assistance |

### Connect to the Online MCP Server

The MCP server is deployed as a separate Render web service.

**Endpoint:**

```text
https://jatri-mcp.onrender.com/mcp
```

This URL is an MCP protocol endpoint, not a normal web page. Opening it directly in a browser may return an error such as `Missing session ID`. This is expected when the endpoint is accessed without an MCP client session.

To test the server, use MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Then:

1. Open the MCP Inspector interface.
2. Select **Streamable HTTP** as the transport.
3. Enter `https://jatri-mcp.onrender.com/mcp` as the server URL.
4. Click **Connect**.
5. Open the Tools, Resources, and Prompts sections to explore the available capabilities.

> **Note:** The online MCP server is provided for demonstration. Its tools are read-only and the server currently has no authentication. It runs on Render's free tier, so the first request after inactivity may take about a minute.

### Run MCP Locally over HTTP

With Docker Compose:

```bash
docker compose up -d mcp
```

Local endpoint:

```text
http://localhost:8765/mcp
```

### Run MCP over stdio

```bash
cd backend
uv run python -m app.mcp.server --transport stdio
```

stdio starts the MCP server as a local process launched by an MCP client. It is intended for local MCP integrations and is not a hosted HTTP endpoint.

It uses the database configured in the local environment.

---

## Deployment

Jatri uses separate deployment services for the frontend, backend API, and MCP server.

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| MCP Server | Render (separate web service) |
| Database | Supabase PostgreSQL |
| Vector Storage | Supabase pgvector |
| LLM | Groq API |
| Embeddings | Jina AI API |

### Production URLs

- **Frontend:** https://jatri-psi.vercel.app
- **Backend API:** https://jatri-api.onrender.com
- **Swagger Documentation:** https://jatri-api.onrender.com/docs
- **MCP Server:** https://jatri-mcp.onrender.com/mcp

---

## Target Users

Jatri is primarily designed for:

- Bangladeshi migrant workers.
- People planning to work abroad.
- Individuals researching recruiting agencies.
- Job seekers looking for overseas employment information.
- Users who need accessible migration-related information in Bangla, Banglish, or English.

## Business Potential

Jatri could be offered as an AI-powered migration assistance solution to organizations that work with migrant workers.

| Potential Customers | How They Can Use Jatri |
|---|---|
| Recruiting Agencies | Automate candidate support, answer common questions, and share job and migration information. |
| Migration Training Centers | Build an AI assistant using their training materials and migration guidelines. |
| NGOs and Migrant Support Organizations | Help migrant workers access safe migration information and organizational resources. |
| Migrant Resource Centers | Provide multilingual assistance and reduce repetitive information requests. |
| Government and Development Organizations | Use customized migration information systems for large-scale public support. |

### Business Models

- **SaaS Subscription:** Monthly or yearly access for organizations.
- **Custom AI Solutions:** Customized AI assistants using an organization's own documents and information.
- **Enterprise Licensing:** Dedicated deployments for larger organizations.

Jatri's potential value lies in reducing repetitive support work and making migration-related information easier to access through a multilingual AI assistant.

> These are potential customers and revenue models. Commercial validation, pricing, and payment integration have not yet been completed.

---

## Limitations and Disclaimer

Jatri is designed to provide general migration-related information and assistance. However, it has some limitations:

- Agency information depends on the records available in Jatri and their recorded sources.
- Job information depends on the published job offers maintained in Jatri.
- RAG responses depend on the quality and coverage of approved documents.
- AI-generated responses may contain errors or incomplete information.
- Jatri does not replace official government verification or professional legal advice.

**Jatri AI provides general information, not legal advice.**

Users should verify important migration-related decisions with the relevant official authorities.

---

## Project Demo

A demonstration video covering the following aspects of Jatri will be available here:

- System Architecture
- Application and API Data Flow
- Authentication and Authorization
- AI Agent and LangGraph Workflow
- RAG Document Processing and Retrieval
- MCP Integration
- Live Application Demonstration

[Watch Jatri Project Demo](https://drive.google.com/file/d/1pWaWLhEAGvXgq86rPu10K41omWNGJUCp/view?usp=sharing)

---

## Author

**Fahim Sahriar**

- GitHub: [github.com/fahim313](https://github.com/fahim313)

---

## License

Add the selected open-source license here if the repository includes one.

If no license has been added, the project should not be assumed to be open-source for reuse or redistribution.
