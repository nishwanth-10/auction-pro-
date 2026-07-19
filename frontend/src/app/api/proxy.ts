const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function proxyRequest(req: Request, path: string): Promise<Response> {
  const method = req.method;
  const url = new URL(req.url);
  const queryString = url.search;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  const authHeader = req.headers.get("authorization");
  if (authHeader) {
    headers["Authorization"] = authHeader;
  }

  const body = method !== "GET" && method !== "HEAD" ? await req.text() : undefined;

  try {
    const response = await fetch(`${API_BASE}${path}${queryString}`, {
      method,
      headers,
      body,
    });

    const data = response.headers.get("content-type")?.includes("application/json")
      ? await response.json()
      : await response.text();

    return Response.json(data, { status: response.status });
  } catch (err) {
    return Response.json(
      { detail: "Backend unreachable" },
      { status: 503 },
    );
  }
}
