# QABuddyAI — Web UI (Next.js, for Vercel)

Next.js chat UI for QABuddyAI. It talks to the FastAPI backend through its own
**server-side API routes** (`/api/ask`, `/api/health`), which proxy to the
backend. The browser never calls the backend directly — this avoids CORS,
avoids mixed-content, and keeps the backend URL hidden.

## Local dev

```bash
cp .env.local.example .env.local   # set BACKEND_URL (defaults to http://localhost/api)
npm install
npm run dev                        # http://localhost:3000
```

With the docker-compose backend running locally, `BACKEND_URL=http://localhost/api`
lets the UI answer questions end-to-end.

## Environment variables (set these in Vercel too)

| Var           | Meaning                                            | Example |
|---------------|----------------------------------------------------|---------|
| `BACKEND_URL` | Base URL of the FastAPI backend (server-side only) | `https://api.your-domain.com` |
| `BACKEND_KEY` | Shared secret sent as `X-QAB-Key`; must match the backend | A long random secret |

> A UI deployed to Vercel **cannot reach `http://localhost`** — set `BACKEND_URL`
> to a publicly reachable HTTPS backend (for example, a Docker host with TLS)
> before questions will work. Until then the UI loads fine and shows
> "backend unreachable".

For nginx as configured in this repository, include the `/api` prefix in the
URL (for example, `https://api.example.com/api`). Use the URL without `/api`
only when the FastAPI service itself is exposed at the origin root. Configure
the same `BACKEND_KEY` in the backend host and Vercel. Never put the Groq key
in the web project's variables or client-side code.

The web proxy is public even when `BACKEND_KEY` is set: it does not provide
end-user authentication or rate limiting. Add both before using private data
or allowing unrestricted access to a paid model.

## Deploy to Vercel

Create a **separate Vercel project** with `chapter_08_QABuddy_AI/web` as its
root directory and Next.js as its framework. Do not reuse the repository's
root static-site configuration or a project belonging to another app.
Set `BACKEND_URL` and `BACKEND_KEY` as server-side environment variables and
redeploy after changing them.

```bash
vercel login          # one-time, interactive
vercel                # preview deploy (link project on first run)
vercel --prod         # production deploy
```

Or import the repo at vercel.com and set the env vars in the dashboard.
