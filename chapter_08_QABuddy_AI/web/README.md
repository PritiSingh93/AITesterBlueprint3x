# QABuddyAI — Serverless Web UI

The Next.js app connects directly to **Upstash Vector** for retrieval and **Groq** for answer generation. No FastAPI, Docker backend, Qdrant, TEI, or Oracle VM is required.

## 1. Create an Upstash Vector index

1. Open <https://console.upstash.com/vector>.
2. Create a **dense** index with:
   - Embedding model: `openai/text-embedding-3-small`
   - Region: the nearest supported region
   - Free plan
3. Copy the REST URL and REST token from the index details.

Do not use the old Vercel `BACKEND_URL` or `BACKEND_KEY` variables for this setup.

## 2. Configure local environment

Copy `.env.local.example` to `.env.local`, then fill in:

```env
UPSTASH_VECTOR_REST_URL=https://your-index-vector.upstash.io
UPSTASH_VECTOR_REST_TOKEN=your_upstash_token
GROQ_API_KEY=your_new_groq_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Never use a `NEXT_PUBLIC_` prefix. Never commit `.env.local` or paste credentials into source control.

## 3. Ingest the existing sources

From the chapter directory:

```bash
python -m pip install upstash-vector pypdf
set UPSTASH_VECTOR_REST_URL=https://your-index-vector.upstash.io
set UPSTASH_VECTOR_REST_TOKEN=your_upstash_token
python web/scripts/ingest_upstash.py
```

PowerShell on Windows uses `$env:UPSTASH_VECTOR_REST_URL` and `$env:UPSTASH_VECTOR_REST_TOKEN` instead of `set`.

The script ingests:

- `VWO_2000_Test_Cases.csv` — one test-case vector per row
- `eCommerce_requirement_Document.pdf` — one vector per non-empty PDF page

It should report roughly 2,000-plus vectors. The Upstash free plan has request and storage limits; stay within them.

Use `python web/scripts/ingest_upstash.py --reset` only when you intentionally
want to replace all existing vectors, for example after cleaning source text.

## 4. Run and build

```bash
npm install
npm run typecheck
npm run build
npm run dev
```

The UI calls `/api/health` and `/api/ask` directly. There is no proxy to a separate server.

## 5. Deploy to Vercel

Set these as **server-side Production** environment variables in the `qabuddy-rag-portfolio` project:

- `UPSTASH_VECTOR_REST_URL`
- `UPSTASH_VECTOR_REST_TOKEN`
- `GROQ_API_KEY`
- `GROQ_MODEL` (optional; default is `llama-3.3-70b-versatile`)

Redeploy after adding or changing variables:

```bash
vercel deploy --prod --cwd chapter_08_QABuddy_AI/web
```

## Security

These environment variables protect credentials server-side, but public users can still call the chat routes. Before public use with confidential data or high-cost APIs, add user authentication and rate limiting.

Rotate the Groq key that was previously present in repository environment files. The Groq key must be created anew and never committed.
