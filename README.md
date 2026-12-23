
# Knowledge Management System (KMS)

## Overview

The Knowledge Management System (KMS) is an AI-powered application that allows multiple organizations to securely upload, manage, and interact with their documents.

The application uses Retrieval-Augmented Generation (RAG) to generate answers based on uploaded PDF documents and RabbitMQ to handle document processing in the background.

## Features

- User registration and login
- JWT-based authentication
- Organization creation and membership management
- Role-based access control
- Organization-level data isolation
- PDF upload and deletion
- Asynchronous document processing using RabbitMQ
- Document processing status tracking
- Vector storage and retrieval
- Hybrid search and RAG-based question answering
- Exception handling

## Tech Stack

| Technology | Purpose |
|------------|---------|
| Python | Programming language |
| FastAPI | Backend API development |
| MongoDB | User, organization and document metadata storage |
| Qdrant | Vector database |
| RabbitMQ | Message queue |
| Pika | RabbitMQ integration |
| LangChain | RAG implementation |
| JWT | Authentication |
| Streamlit | User interface |
| AWS EC2 | Cloud deployment |
| uv | Dependency management |

## System Architecture

The application consists of the following components:

- **Frontend:** Streamlit-based user interface.
- **Backend:** FastAPI for handling API requests.
- **Database:** MongoDB for storing application data.
- **Message Queue:** RabbitMQ for managing background jobs.
- **Worker:** Processes uploaded documents asynchronously.
- **Vector Database:** Qdrant for storing and retrieving embeddings.
- **RAG Pipeline:** Retrieves relevant document content and generates answers.

## Application Workflow

1. The user registers and logs into the application.
2. A JWT token is generated for authentication.
3. The user creates or joins an organization.
4. The user uploads a PDF document.
5. A document processing job is published to RabbitMQ.
6. The background worker consumes the job.
7. The document is extracted, chunked and converted into embeddings.
8. Embeddings are stored in Qdrant.
9. The user asks questions about the uploaded documents.
10. The RAG pipeline retrieves relevant content and generates an answer.

## Security

- Password hashing
- JWT-based authentication
- Protected API endpoints
- Organization-based access control
- Role-based permissions
- Isolation of organizational data
- Environment variables for sensitive credentials

## Installation and Setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment variables

Create a `.env` file in the root directory and configure the required credentials for:

- MongoDB
- Qdrant
- RabbitMQ
- LLM API
- JWT secret key

### 3. Start the FastAPI backend

```bash
uv run uvicorn main:app --reload
```

### 4. Start the RabbitMQ consumer

Open a separate terminal:

```bash
uv run python -m messaging.consumer
```

### 5. Start the Streamlit frontend

Open another terminal:

```bash
uv run streamlit run frontend/app.py
```

## API Documentation

FastAPI provides interactive API documentation through Swagger UI.

http://127.0.0.1:8000/docs

## Frontend

The Streamlit interface is designed to provide:

- User registration and login
- Organization management
- Document upload and deletion
- Document processing status
- Interactive document-based question answering

## Testing

Backend functionality has been tested using Swagger UI, including authentication, document processing, organization management and access control.

## Project Status

- [x] Backend development
- [x] Authentication and authorization
- [x] Multi-organization support
- [x] RabbitMQ integration
- [x] RAG implementation
- [x] Backend API testing
- [ ] Streamlit frontend integration
- [ ] Bug fixes and improvements
- [ ] AWS EC2 deployment
- [ ] Final integration testing

## Author

Shehreen Mansoori
