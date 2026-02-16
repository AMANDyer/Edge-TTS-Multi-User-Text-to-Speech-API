# Edge TTS – Multi-User Text-to-Speech API

A lightweight, multi-tenant **Text-to-Speech (TTS)** service built with **FastAPI** and **Microsoft Edge TTS** (free, high-quality voices from Microsoft).  
Supports per-user API keys, monthly character quotas (Redis), usage logging (MySQL), and admin-friendly endpoints.

Perfect for building podcast generators, voice assistants, or any application needing natural-sounding speech in 100+ languages and accents.

## Features

- Multiple users with unique API keys
- Monthly character quota & rate limiting (Redis-backed)
- High-quality TTS voices (via `edge-tts` – Microsoft Edge)
- Usage logging per request (text, chars, voice, file size)
- MySQL storage for users and logs
- Swagger UI for easy testing (`/docs`)
- Dockerized Redis for fast quota checks

## Tech Stack

| Component       | Technology                  |
|------------------|-----------------------------|
| Backend         | FastAPI (Python)            |
| TTS Engine      | edge-tts                    |
| Database        | MySQL (SQLAlchemy async)    |
| Quota / Cache   | Redis (Docker)              |
| Auth            | Simple API key header       |
| Docs            | Swagger UI (auto-generated) |

## Quick Start

### Prerequisites

- Python 3.10+
- Docker (for Redis)
- MySQL server (local or cloud)

### Installation

```bash
# Clone the project
git clone <your-repo-url>
cd edge-tts-saas

# Create and activate virtual environment
python -m venv env
# Windows
.\env\Scripts\Activate.ps1
# Linux/Mac
# source env/bin/activate

# Install dependencies
pip install -r requirements.txt

# or manually:
pip install fastapi uvicorn sqlalchemy aiomysql pydantic pydantic-settings redis edge-tts httpx aiohttp python-dotenv