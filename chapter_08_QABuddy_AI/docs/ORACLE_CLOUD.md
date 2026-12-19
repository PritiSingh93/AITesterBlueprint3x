# Oracle Cloud Always Free backend

This is a deployment guide, not a guarantee of availability or capacity. The
ARM64 image and Compose configuration have been inspected, but the complete
stack still needs to be tested on a provisioned Oracle VM.

## 1. Create a VM

In Oracle Cloud, create a **Compute instance** in your home region. Select an
**Always Free-eligible** Ubuntu image and the **VM.Standard.A1.Flex** shape.
Oracle currently documents up to 2 OCPUs and 12 GB RAM total for an Always
Free tenancy; your available limits can depend on existing resources. Use a
public IPv4 address and the default boot volume if it fits your free allowance.
Check that every selected resource is free-eligible before creating it. If the
region reports no capacity, try another availability domain or try later.

Create or upload an SSH public key and keep its corresponding **private key**
secure on your own computer. Never paste passwords, private keys, API keys, or
card details into a chat. Restrict SSH (TCP 22) to your own IP address; permit
inbound TCP 80 and 443 in the OCI network rules and the VM firewall. Keep
Qdrant and the embedding services private. Oracle may reclaim idle instances.

## 2. DNS and HTTPS

Point a public DNS hostname that you control at the VM's public IPv4 address.
Set `QABUDDY_DOMAIN` to that hostname without `https://` or a path. Caddy will
request and renew a certificate automatically once public DNS and ports 80/443
are working. A domain provider may charge; do not assume one is included.

## 3. Prepare the host

Connect to the Ubuntu VM with SSH. Install Docker Engine and its Compose plugin
using the [official Ubuntu installation guide](https://docs.docker.com/engine/install/ubuntu/).
Then clone this repository and enter `chapter_08_QABuddy_AI`. Make sure the
repository and the source documents are authorized for the cloud host.

Copy `.env.example` to `.env` and edit `.env` directly on the VM. Set:

- `GROQ_API_KEY`: a newly rotated Groq key; never put it in Git or Vercel.
- `BACKEND_KEY`: a long random secret, also used by the Vercel proxy.
- `QABUDDY_DOMAIN`: the public DNS hostname from step 2.

Keep `.env` private. `BACKEND_KEY` protects direct access to the API but does
not authenticate visitors using the public Vercel UI. Add user authentication
and rate limiting before exposing private data or a paid AI budget to the web.

## 4. Start and ingest

From the chapter directory on the VM:

```bash
docker compose -f docker-compose.yml -f docker-compose.oracle.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.oracle.yml logs --tail=100 tei-embed tei-rerank backend caddy
```

Wait for both model servers to download their models and become healthy. Model
downloads and initial ingestion may be slow on an Always Free CPU. For a fresh
Qdrant database, force the first ingestion: the Git repository contains an old
manifest that otherwise causes existing documents to be skipped.

```bash
docker compose -f docker-compose.yml -f docker-compose.oracle.yml exec backend python ingest/run_full_ingest.py --source all --full
```

Check the output for ingestion errors; the script may continue after individual
failures. Source documents currently in the repository are only a starting
point, not a complete QA knowledge base. Re-run the evaluation with real
questions before making retrieval-quality claims.

## 5. Connect Vercel

In the `qabuddy-rag-portfolio` Vercel project, configure these **server-side**
Production environment variables and redeploy:

- `BACKEND_URL`: `https://<your-hostname>/api`
- `BACKEND_KEY`: exactly the same secret used on the VM.

Do not use a `NEXT_PUBLIC_` prefix. Verify the Vercel health indicator, ask a
real question, and inspect its sources. A healthy indicator alone does not
prove that retrieval and generation work.

The Oracle override uses the ARM64 TEI 1.10 image instead of the x86-only 1.6
image, so confirm embedding and reranking compatibility with the actual models.
Review logs if services fail; neither inference performance nor full-stack
operation has yet been verified on an Oracle VM.