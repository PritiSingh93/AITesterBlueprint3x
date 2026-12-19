import { NextResponse } from "next/server";

const BACKEND_URL = (process.env.BACKEND_URL ?? (process.env.NODE_ENV === "development" ? "http://localhost/api" : "")).replace(/\/+$/, "");
const BACKEND_KEY = process.env.BACKEND_KEY ?? "";

export const dynamic = "force-dynamic";

export async function GET() {
  if (!BACKEND_URL) {
    return NextResponse.json({ healthy: false, services: {}, error: "Backend not configured" }, { status: 503 });
  }
  const headers: Record<string, string> = {};
  if (BACKEND_KEY) headers["X-QAB-Key"] = BACKEND_KEY;

  try {
    const res = await fetch(`${BACKEND_URL}/health`, {
      headers,
      signal: AbortSignal.timeout(15_000),
    });
    if (!res.ok) {
      return NextResponse.json({ healthy: false, services: {}, error: "Backend unavailable" }, { status: 502 });
    }
    const data = await res.json();
    return NextResponse.json({ healthy: data.healthy === true, services: data.services ?? {} });
  } catch {
    return NextResponse.json(
      { healthy: false, services: {}, error: "Backend unavailable" },
      { status: 502 },
    );
  }
}
