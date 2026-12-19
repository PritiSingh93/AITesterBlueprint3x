import { NextResponse } from "next/server";

const UPSTASH_URL = (process.env.UPSTASH_VECTOR_REST_URL ?? "").replace(/\/+$/, "");
const UPSTASH_TOKEN = process.env.UPSTASH_VECTOR_REST_TOKEN ?? "";
const GROQ_API_KEY = process.env.GROQ_API_KEY ?? "";

export const dynamic = "force-dynamic";

export async function GET() {
  const services: Record<string, string> = {};

  if (!UPSTASH_URL || !UPSTASH_TOKEN) {
    services.upstash = "error: credentials missing";
  } else {
    try {
      const response = await fetch(`${UPSTASH_URL}/info`, {
        headers: { Authorization: `Bearer ${UPSTASH_TOKEN}` },
        signal: AbortSignal.timeout(10_000),
      });
      services.upstash = response.ok ? "ok" : `error: HTTP ${response.status}`;
    } catch {
      services.upstash = "error: unreachable";
    }
  }

  services.groq = GROQ_API_KEY ? "ok (key set)" : "error: GROQ_API_KEY missing";
  const healthy = Object.values(services).every((value) => value.startsWith("ok"));

  return NextResponse.json(
    { healthy, services },
    { status: healthy ? 200 : 503 },
  );
}
