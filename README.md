# Distributed Job Queue

A Python-based distributed job processing system that allows applications to submit background tasks and execute them using independent workers. It supports job retries, failure handling, worker heartbeats, crash recovery and AI-powered failure diagnosis.

## Overview

Processing time-consuming tasks directly inside an API request can make applications slow and unreliable.

This project solves that problem by separating job submission from job execution. Applications submit jobs through REST APIs, and background workers process them independently.

The system also includes an optional AI-powered failure analysis feature that helps explain job errors and suggests possible solutions.

## Key Features

- **Job Submission:** Submit background jobs through REST APIs.
- **Distributed Workers:** Workers independently fetch and execute available jobs.
- **Priority Handling:** Support prioritised job processing.
- **Automatic Retries:** Retry failed jobs based on configured retry policies.
- **Crash Recovery:** Recover jobs when workers unexpectedly stop.
- **Worker Heartbeats:** Monitor worker activity and availability.
- **Idempotency:** Prevent duplicate processing of repeated job submissions.
- **Job Monitoring:** Track job status and execution results.
- **AI Failure Diagnosis:** Analyse job errors and generate possible explanations.
- **API Authentication:** Protect job-related endpoints using API keys.
- **Automated Testing:** Test core application functionality using Pytest.
- **Docker Support:** Run the application using Docker Compose.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| FastAPI | REST API development |
| PostgreSQL | Persistent job storage |
| Redis | Supporting queue infrastructure |
| Pytest | Automated testing |
| Docker | Containerisation |
| GitHub Actions | CI automation |
| Anthropic API | AI-powered failure diagnosis |

## System Architecture

```text
             Client Application
                     |
                     v
              FastAPI Backend
                     |
                     v
              Job Submission
                     |
                     v
              PostgreSQL DB
                     |
                     v
              Background Workers
                     |
              +------+------+
              |             |
              v             v
          Execution     Retry / Recovery
              |
              v
          Job Results
              |
              v
        AI Failure Analysis
```

## Project Structure

```text
distributed-job-queue/
│
├── app/
│   ├── main.py
│   ├── worker.py
│   └── queue.py
│
├── tests/
│
├── .github/
│   └── workflows/
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Docker Desktop (recommended)
- Git

### Option 1: Run using Docker

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/distributed-job-queue.git
cd distributed-job-queue
```

Build and start the services:

```bash
docker compose up --build
```

Open the API documentation:

```text
http://localhost:8000/docs
```

### Option 2: Run locally using Python

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the API server:

```bash
uvicorn app.main:app --reload
```

Open another terminal, activate the virtual environment and start the worker:

```bash
python -m app.worker
```

## How to Use

### 1. Submit a Job

Open the Swagger API documentation:

```text
http://localhost:8000/docs
```

Find the `POST /jobs` endpoint.

Example request:

```json
{
  "type": "word_count",
  "payload": {
    "text": "hello job queue"
  }
}
```

Add the API key in the `x-api-key` header.

### 2. Check Job Status

Use the returned job ID with:

```text
GET /jobs/{job_id}
```

The system returns information about the submitted job, including its current status and execution result.

### 3. Run Automated Tests

Execute:

```bash
python -m pytest -q
```

## AI Integration

The project includes an optional AI-powered failure diagnosis feature.

When a job fails, the system can use an LLM to:

- Analyse the available error information.
- Explain the possible reason for failure.
- Suggest debugging approaches.
- Provide possible solutions.

AI diagnosis requires an Anthropic API key and may incur API usage charges.

## Learning Outcomes

This project demonstrates practical understanding of:

- Backend application development.
- REST API design.
- Database integration.
- Background job processing.
- Distributed worker architecture.
- Retry mechanisms and fault tolerance.
- Idempotent operations.
- Worker monitoring and recovery.
- Docker-based development.
- AI API integration.
- Automated testing and CI.

## Future Improvements

- Web-based job monitoring dashboard.
- Real-time job status updates.
- Advanced rate limiting.
- Job scheduling.
- Multiple worker management.
- Improved monitoring and logging.
- Performance and load testing.

## Author

**Sarthak Bhosale**

GitHub: https://github.com/DTfrezer

LinkedIn: https://linkedin.com/in/sarthak-bhosale-b31480309

---

*Built as a backend engineering project to explore distributed job processing, reliability and modern AI integration.*
