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

    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (error) {
    return NextResponse.json(
      { error: "Prediction request failed" },
      { status: 500 }
    );
  }
}