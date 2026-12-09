# Deployment Guide

This repository runs as two services: a FastAPI backend and a Next.js frontend.
The backend performs research and exposes REST and WebSocket APIs; the frontend
connects to it through `NEXT_PUBLIC_SUYUAN_API_URL`.

## Prerequisites

- Docker and Docker Compose
- At least 2 GB RAM and 1 CPU for light workloads
- An LLM API key and a search-provider API key

Copy `.env.example` to `.env` and fill in only the providers you use. Never
commit `.env` or production secrets.

At minimum, the default OpenAI and Tavily configuration requires:

```dotenv
OPENAI_API_KEY=
TAVILY_API_KEY=
NEXT_PUBLIC_SUYUAN_API_URL=http://127.0.0.1:8000
```

Model selection can be changed with `FAST_LLM`, `SMART_LLM`, `STRATEGIC_LLM`
and `EMBEDDING`. See `.env.example` for the supported project settings.

## Docker Compose

From the repository root, run:

```bash
docker compose up --build -d
```

The current Compose configuration exposes:

- Frontend: `http://localhost:3002`
- Backend: `http://localhost:8000`
- Backend health check: `http://localhost:8000/`
- Generated OpenAPI UI: `http://localhost:8000/docs`

View and stop the services with:

```bash
docker compose logs -f
docker compose down
```

The `suyuan-tests` service is optional and runs only through the test
profile:

```bash
docker compose --profile test run --rm suyuan-tests
```

## Production Image

`Dockerfile.fullstack` builds the frontend and backend into one image managed by
Supervisor and Nginx:

```bash
docker build -f Dockerfile.fullstack -t suyuan:local .
docker run -d --name suyuan \
  --env-file .env \
  -p 3000:3000 \
  -p 8000:8000 \
  -v "$(pwd)/my-docs:/usr/src/app/my-docs" \
  -v "$(pwd)/outputs:/usr/src/app/outputs" \
  -v "$(pwd)/data:/usr/src/app/data" \
  -v "$(pwd)/logs:/usr/src/app/logs" \
  suyuan:local
```

For a public deployment, terminate TLS at a reverse proxy or load balancer.
Forward frontend traffic to port 3000, backend REST traffic to port 8000, and
preserve WebSocket upgrade headers for `/ws`.

## Persistent Data

Back up these paths before upgrades:

- `data/reports.json`: saved reports and report chat history
- `outputs/`: generated Markdown, PDF, DOCX, images and research logs
- `my-docs/`: uploaded source documents
- `logs/`: application logs; optional for restore

`REPORT_STORE_PATH` can override the report history path. `DOC_PATH` can
override the local-document directory.

## Upgrade and Rollback

1. Back up `data/`, `outputs/` and `my-docs/`.
2. Pull or check out the intended release.
3. Rebuild with `docker compose build --pull`.
4. Start with `docker compose up -d`.
5. Verify `/`, `/docs`, the frontend, a WebSocket research run and report export.

To roll back, check out the previous known-good release, rebuild the containers,
and restore the backed-up persistent directories if their contents changed.

## Troubleshooting

- Backend logs: `docker compose logs -f suyuan`
- Frontend logs: `docker compose logs -f suyuan-nextjs`
- Confirm configuration: `docker compose config`
- Confirm backend status: `curl http://127.0.0.1:8000/`
- If the frontend cannot connect, verify `NEXT_PUBLIC_SUYUAN_API_URL` is reachable
  from the user's browser, not only from inside the container network.
