import { proxyRequest } from "../../proxy";

export async function POST(req: Request) {
  return proxyRequest(req, "/api/v1/auth/register");
}
