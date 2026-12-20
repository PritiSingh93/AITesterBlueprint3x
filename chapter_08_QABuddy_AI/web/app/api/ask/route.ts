import { NextRequest, NextResponse } from "next/server";

const UPSTASH_URL = (process.env.UPSTASH_VECTOR_REST_URL ?? "").replace(/\/+$/, "");
const UPSTASH_TOKEN = process.env.UPSTASH_VECTOR_REST_TOKEN ?? "";
const GROQ_API_KEY = process.env.GROQ_API_KEY ?? "";
const GROQ_MODEL = process.env.GROQ_MODEL ?? "llama-3.3-70b-versatile";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

type Source = {
  n: number;
  source: string;
  source_type: string;
  score: number;
  module?: string;
  text: string;
};

function upstashHeaders() {
  return {
    Authorization: `Bearer ${UPSTASH_TOKEN}`,
    "Content-Type": "application/json",
  };
}

function upstashMatches(payload: unknown): Array<Record<string, unknown>> {
  if (Array.isArray(payload)) return payload as Array<Record<string, unknown>>;
  if (typeof payload !== "object" || payload === null) return [];
  const envelope = payload as Record<string, unknown>;
  const result = envelope.result ?? envelope.matches;
  return Array.isArray(result) ? result as Array<Record<string, unknown>> : [];
}

export async function POST(req: NextRequest) {
  if (!UPSTASH_URL || !UPSTASH_TOKEN) {
    return NextResponse.json({ error: "Upstash Vector is not configured." }, { status: 503 });
  }
  if (!GROQ_API_KEY) {
    return NextResponse.json({ error: "Groq is not configured." }, { status: 503 });
  }

  let body: { question?: string; filters?: Record<string, unknown> | null; top_k?: number };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const question = body.question?.trim() ?? "";
  if (question.length < 3 || question.length > 4000) {
    return NextResponse.json({ error: "Question must contain 3 to 4000 characters." }, { status: 400 });
  }

  const topK = Math.min(Math.max(body.top_k ?? 8, 3), 15);

  try {
    const queryRes = await fetch(`${UPSTASH_URL}/query`, {
      method: "POST",
      headers: upstashHeaders(),
      body: JSON.stringify({
        data: question,
        topK: Math.max(topK * 3, 20),
        includeMetadata: true,
        includeData: true,
      }),
      signal: AbortSignal.timeout(20_000),
    });

    if (!queryRes.ok) {
      const detail = (await queryRes.text()).slice(0, 500);
      throw new Error(`Vector query failed with status ${queryRes.status}: ${detail}`);
    }

    const matches = upstashMatches(await queryRes.json());
    const filterTypes = Array.isArray(body.filters?.source_type)
      ? body.filters?.source_type as string[]
      : [];
    const moduleFilter = typeof body.filters?.module === "string"
      ? (body.filters.module as string).trim().toLowerCase()
      : "";

    const sources: Source[] = (Array.isArray(matches) ? matches : [])
      .filter((match) => {
        const metadata = (match.metadata && typeof match.metadata === "object"
          ? match.metadata
          : {}) as Record<string, unknown>;
        if (filterTypes.length && !filterTypes.includes(String(metadata.source_type ?? ""))) return false;
        if (moduleFilter && !String(metadata.module ?? "").toLowerCase().includes(moduleFilter)) return false;
        return true;
      })
      .slice(0, topK)
      .map((match, index) => {
        const metadata = (match.metadata && typeof match.metadata === "object"
          ? match.metadata
          : {}) as Record<string, unknown>;
        return {
          n: index + 1,
          source: String(metadata.source ?? metadata.tc_id ?? "Knowledge source"),
          source_type: String(metadata.source_type ?? "doc"),
          score: Number(match.score ?? 0),
          module: typeof metadata.module === "string" ? metadata.module : undefined,
          text: String(match.data ?? ""),
        };
      });

    if (!sources.length) {
      return NextResponse.json({
        answer: "Not found in the knowledge base — no matching indexed context was returned.",
        citations: [],
        sources: [],
      });
    }

    const context = sources.map((source) =>
      `[${source.n}] ${source.source}\n${source.text}`,
    ).join("\n\n");

    const completionRes = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${GROQ_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: GROQ_MODEL,
        temperature: 0.1,
        messages: [
          {
            role: "system",
            content:
              "You are QABuddyAI. Answer only from the numbered context below. " +
              "Cite every factual claim with one or more context numbers such as [1]. " +
              "If the context does not contain the answer, say that it is not found. " +
              "Do not invent JIRA IDs, test IDs, requirements, or results.",
          },
          { role: "user", content: `Context:\n${context}\n\nQuestion:\n${question}` },
        ],
      }),
      signal: AbortSignal.timeout(55_000),
    });

    if (!completionRes.ok) {
      throw new Error(`Answer generation failed with status ${completionRes.status}`);
    }

    const completion = await completionRes.json();
    const answer = completion.choices?.[0]?.message?.content?.trim();
    if (!answer) {
      throw new Error("Answer generation returned no text");
    }

    return NextResponse.json({ answer, citations: sources.map((source) => source.n), sources });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown server error";
    console.error("QABuddy serverless RAG failed:", message);
    return NextResponse.json({ error: "The QA backend could not process this request." }, { status: 502 });
  }
}
