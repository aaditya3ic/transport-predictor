import { NextResponse } from "next/server";

export async function POST(req: Request) {
  try {
    const baseUrl = process.env.BACKEND_URL?.replace(/\/$/, "");
    if (!baseUrl) {
      return NextResponse.json(
        { error: "BACKEND_URL is not configured" },
        { status: 500 }
      );
    }

    const body = await req.json();
    const { mode, ...payload } = body;
    const endpoint = mode === "train" ? "/api/predict/train" : "/api/predict/flight";

    const upstream = await fetch(`${baseUrl}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const rawText = await upstream.text();
    try {
      const data = JSON.parse(rawText);
      return NextResponse.json(data, { status: upstream.status });
    } catch {
      return NextResponse.json(
        { error: "Upstream did not return JSON", status: upstream.status, raw: rawText.slice(0, 300) },
        { status: 502 }
      );
    }
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Prediction request failed" },
      { status: 500 }
    );
  }
}