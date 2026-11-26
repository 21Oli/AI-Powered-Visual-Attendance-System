import { proxyBackendRequest } from "../../../../../lib/server/handler";
import type { ProxyMethod } from "../../../../../lib/server/proxy";

/**
 * Same-origin business BFF (`/api/v1/backend/...`).
 *
 * The browser talks only to this route; the handler forwards an allowlisted
 * method/path pair to the loopback FastAPI service using the server-only
 * `BACKEND_BASE_URL`. It never accepts a destination from the client, never
 * follows redirects, never adds CORS headers, and never logs a request body,
 * employee record, attendance payload or cookie.
 *
 * The `/api/v1` prefix is required, exactly as on `/api/v1/auth/...`: the
 * backend issues its session cookie with `Path=/api/v1`, so a browser only
 * attaches it to `/api/v1/...` requests. Hosting this BFF at `/api/backend`
 * (CP6b) meant the cookie never arrived, every business call was rejected with
 * `401 AUTHENTICATION_REQUIRED`, and widening the cookie path was rejected in
 * favour of moving the BFF under the existing narrow scope. The cookie is
 * forwarded only for the allowlisted authenticated routes, decided by the
 * shared table in `src/lib/server/proxy.ts` — never by anything the client
 * sends.
 */

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

interface RouteContext {
  readonly params: Promise<{ readonly path?: readonly string[] }>;
}

async function guarded(
  method: ProxyMethod,
  request: Request,
  context: RouteContext,
): Promise<Response> {
  const { path } = await context.params;
  return proxyBackendRequest(method, request, { path });
}

export async function GET(request: Request, context: RouteContext) {
  return guarded("GET", request, context);
}

export async function POST(request: Request, context: RouteContext) {
  return guarded("POST", request, context);
}

export async function PATCH(request: Request, context: RouteContext) {
  return guarded("PATCH", request, context);
}
