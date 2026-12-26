# AI Customer Support Platform

A multi-company support app. Each company uploads its documents, an AI answers its visitors from them, and a human agent takes over when the AI cannot answer.

## Features

- Company registration, JWT login and admin/agent roles
- Data kept separate between companies
- PDF and DOCX upload with document-based answers (embeddings and vector search)
- Live chat over WebSockets
- Handoff to a human agent through support tickets
- Chat widget that any website can add with one script tag
- Backup AI model and rate limiting

## Tech stack

React, Vite, Tailwind CSS, FastAPI, SQLAlchemy, Alembic, PostgreSQL, pgvector, Google Gemini API, Docker, pytest

## Screenshots

![Chat widget](screenshots/chat.png)
![Admin screen](screenshots/admin.png)
![Agent screen](screenshots/agent.png)

## Run it locally

```powershell
docker compose up -d
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:

```
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/support
SECRET_KEY=your_long_random_string
GEMINI_API_KEY=your_key
```

Then start the backend:

```powershell
alembic upgrade head
uvicorn app.main:app --reload
```

And the frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/admin` to register a company.