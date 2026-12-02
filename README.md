# Alumni Connect

WhatsApp-first alumni networking and meetup coordination platform.

## Prerequisites

- Python 3.12+ recommended
- Docker with Docker Compose
- PostgreSQL and Redis are provided as containers

## Local setup

```powershell
Copy-Item .env.example .env
python -m pip install virtualenv
python -m virtualenv .venv
.\\.venv\\Scripts\\python.exe -m pip install --upgrade pip
.\\.venv\\Scripts\\python.exe -m pip install -e .
.\\.venv\\Scripts\\python.exe -m pip install 'httpx>=0.28,<1' 'pytest>=8.3,<9' 'pytest-asyncio>=0.24,<1' 'ruff>=0.9,<1' 'mypy>=1.14,<2'
& .\\.venv\\Scripts\\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload
```

With Docker Desktop:

```powershell
docker compose up --build
```

Health endpoints:

- `GET /health/live`
- `GET /health/ready`

Run checks:

```powershell
pytest
ruff format .
ruff check .
mypy app
alembic upgrade head
```
