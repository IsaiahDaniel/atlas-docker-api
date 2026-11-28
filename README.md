# Project Atlas

A small Node.js service backed by PostgreSQL.

## Requirements
- Docker Engine and Docker Compose
- Git, curl

## Start
```bash
docker compose up --build
```

## Expected endpoints
- `GET /` — service information
- `GET /health` — dependency health
- `POST /items` — create an item
- `GET /items` — list items

Example:
```bash
curl http://localhost:8000/
curl http://localhost:8000/health
curl -X POST http://localhost:8000/items -H 'Content-Type: application/json' -d '{"name":"first item"}'
curl http://localhost:8000/items
```

PostgreSQL should store items durably. 
