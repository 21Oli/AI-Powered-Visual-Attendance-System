import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GET, PATCH, POST } from "../src/app/api/v1/backend/[...path]/route";
import { PROXY_PREFIX, buildProxyUrl } from "../src/lib/api/client";

const BACKEND = "http://backend.test:8000";

type Handler = typeof GET;

const handlers: Record<"GET" | "POST" | "PATCH", Handler> = { GET, POST, PATCH };

const fetchMock = vi.fn<typeof fetch>();

function call(
  method: "GET" | "POST" | "PATCH",
  path: string,
  options: {
    body?: string;
    query?: string;
    headers?: Record<string, string>;
  } = {},
) {
  const url = `http://localhost:3000/api/v1/backend/${path}${
    options.query === undefined ? "" : `?${options.query}`
  }`;
  const request = new Request(url, {
    method,
    body: options.body,
    headers: options.headers,
  });
  const segments = path.split("/");
  return handlers[method](request, {
    params: Promise.resolve({ path: segments }),
  });
}

function upstreamJson(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

async function bodyOf(response: Response): Promise<Record<string, unknown>> {
  return (await response.json()) as Record<string, unknown>;
}

beforeEach(() => {
  fetchMock.mockReset();
  fetchMock.mockResolvedValue(upstreamJson({ status: "ok" }));
  vi.stubGlobal("fetch", fetchMock);
  vi.stubEnv("BACKEND_BASE_URL", BACKEND);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("proxy allowlist", () => {
  const approved: ReadonlyArray<{
    method: "GET" | "POST" | "PATCH";
    path: string;
    query?: string;
    body?: string;
    upstream: string;
    status: number;
  }> = [
    { method: "GET", path: "api/v1/health", upstream: `${BACKEND}/api/v1/health`, status: 200 },
    {
      method: "POST",
      path: "api/v1/employees",
      body: JSON.stringify({ employee_id: "E1", full_name: "A Name" }),
      upstream: `${BACKEND}/api/v1/employees`,
      status: 201,
    },
    {
      method: "GET",
      path: "api/v1/employees",
      query: "limit=100",
      upstream: `${BACKEND}/api/v1/employees?limit=100`,
      status: 200,
    },
    {
      method: "GET",
      path: "api/v1/employees/EMP-1",
      upstream: `${BACKEND}/api/v1/employees/EMP-1`,
      status: 200,
    },
    {
      method: "PATCH",
      path: "api/v1/employees/EMP-1",
      body: JSON.stringify({ full_name: "New Name" }),
      upstream: `${BACKEND}/api/v1/employees/EMP-1`,
      status: 200,
    },
    {
      method: "POST",
      path: "api/v1/employees/EMP-1/deactivate",
      upstream: `${BACKEND}/api/v1/employees/EMP-1/deactivate`,
      status: 200,
    },
    {
      method: "GET",
      path: "api/v1/attendance",
      upstream: `${BACKEND}/api/v1/attendance`,
      status: 200,
    },
    {
      method: "POST",
      path: "api/v1/attendance/EMP-1/check-in",
      upstream: `${BACKEND}/api/v1/attendance/EMP-1/check-in`,
      status: 201,
    },
    {
      method: "POST",
      path: "api/v1/attendance/EMP-1/checkout",
      upstream: `${BACKEND}/api/v1/attendance/EMP-1/checkout`,
      status: 201,
    },
  ];

  it.each(approved)("forwards $method /$path", async (entry) => {
    fetchMock.mockResolvedValueOnce(upstreamJson({ ok: true }, entry.status));

    const response = await call(entry.method, entry.path, {
      body: entry.body,
      query: entry.query,
    });

    expect(response.status).toBe(entry.status);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe(entry.upstream);
    expect((init as RequestInit | undefined)?.method).toBe(entry.method);
  });

  it("refuses an unapproved path", async () => {
    const response = await call("GET", "api/v1/admin");

    expect(response.status).toBe(404);
    expect((await bodyOf(response)).error).toEqual({
      code: "PROXY_ROUTE_NOT_ALLOWED",
      message: "That backend route is not available through this dashboard.",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("refuses an unapproved method on an approved path", async () => {
    const response = await call("POST", "api/v1/health");

    expect(response.status).toBe(405);
    expect(response.headers.get("allow")).toBe("GET");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("does not expose a DELETE handler at all", async () => {
    const routeModule: Record<string, unknown> = await import(
      "../src/app/api/v1/backend/[...path]/route"
    );
    expect(routeModule.DELETE).toBeUndefined();
    expect(routeModule.PUT).toBeUndefined();
  });
});

describe("proxy check-in route", () => {
  const CHECKIN = "api/v1/attendance/EMP-1/check-in";

  it("allows only POST for the check-in path", async () => {
    const response = await call("POST", CHECKIN);
    expect(response.status).toBe(200);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    for (const method of ["GET", "PATCH"] as const) {
      const refused = await call(method, CHECKIN);
      expect(refused.status).toBe(405);
      expect(refused.headers.get("allow")).toBe("POST");
    }
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("rejects invalid employee IDs for check-in", async () => {
    for (const path of [
      "api/v1/attendance/../check-in",
      "api/v1/attendance/%2F/check-in",
      "api/v1/attendance/ /check-in",
      "api/v1/attendance/ EMP-1/check-in",
    ]) {
      const response = await call("POST", path);
      expect(response.status).toBe(404);
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("re-encodes a valid employee ID once for check-in", async () => {
    await call("POST", "api/v1/attendance/EMP 1/check-in");
    const [url] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe(`${BACKEND}/api/v1/attendance/EMP%201/check-in`);
  });

  it("forwards the session cookie and Origin unchanged", async () => {
    const origin = "https://attendance.test.invalid";
    await call("POST", CHECKIN, {
      headers: {
        cookie: "theme=dark; va_session=the-token; other=1",
        origin,
        authorization: "Bearer client-token",
      },
    });
    const [, init] = fetchMock.mock.calls[0] ?? [];
    const headers = (init as RequestInit).headers as Record<string, string>;
    expect(headers.cookie).toBe("va_session=the-token");
    expect(headers.origin).toBe(origin);
    expect(Object.keys(headers).sort()).toEqual(["accept", "cookie", "origin"]);
    expect(JSON.stringify(headers)).not.toContain("dark");
    expect(JSON.stringify(headers)).not.toContain("client-token");
  });

  it("never forwards a body for check-in", async () => {
    await call("POST", CHECKIN, {
      body: JSON.stringify({
        event_id: "forged",
        occurred_at: "2020-01-01T00:00:00Z",
      }),
    });
    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect((init as RequestInit).body).toBeUndefined();
    expect(
      ((init as RequestInit).headers as Record<string, string>)["content-type"],
    ).toBeUndefined();
  });

  it("keeps unrelated attendance routes rejected", async () => {
    for (const path of [
      "api/v1/attendance/EMP-1/check-in-extra",
      "api/v1/attendance/EMP-1/checkin",
      "api/v1/attendance/EMP-1/check-in/extra",
    ]) {
      const response = await call("POST", path);
      expect(response.status).toBe(404);
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("proxy path and identifier safety", () => {
  it.each([
    ["api/v1/employees/..", "traversal"],
    ["api/v1/employees/.", "current directory"],
    ["api/v1/employees/a/b", "extra segment"],
    ["api/v1/employees/a%3Fb", "query marker"],
  ])("rejects %s (%s)", async (path) => {
    const response = await call("GET", path);
    expect(response.status).toBe(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("rejects an identifier that is blank or padded", async () => {
    for (const path of ["api/v1/employees/ ", "api/v1/employees/ EMP-1"]) {
      const response = await call("GET", path);
      expect(response.status).toBe(404);
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("re-encodes a decoded identifier exactly once when forwarding", async () => {
    // Next.js hands the handler decoded segments, so this is what a request for
    // /employees/EMP%201 actually looks like.
    await call("GET", "api/v1/employees/EMP 1");

    const [url] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe(`${BACKEND}/api/v1/employees/EMP%201`);
  });

  it("accepts an identifier containing unicode", async () => {
    await call("GET", "api/v1/employees/Renée");

    const [url] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe(`${BACKEND}/api/v1/employees/Ren%C3%A9e`);
  });
});

describe("proxy query handling", () => {
  it("forwards only the supported employee paging parameters", async () => {
    await call("GET", "api/v1/employees", { query: "after=EMP-9&limit=50" });

    const [url] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe(`${BACKEND}/api/v1/employees?after=EMP-9&limit=50`);
  });

  it("rejects an unsupported query parameter", async () => {
    const response = await call("GET", "api/v1/employees", { query: "sort=name" });

    expect(response.status).toBe(400);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "PROXY_REQUEST_INVALID",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("rejects a query on a route that accepts none", async () => {
    const response = await call("GET", "api/v1/attendance", { query: "limit=10" });

    expect(response.status).toBe(400);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it.each(["0", "-1", "abc", "100.5", "10000"])(
    "rejects page size %s",
    async (limit) => {
      const response = await call("GET", "api/v1/employees", { query: `limit=${limit}` });
      expect(response.status).toBe(400);
      expect(fetchMock).not.toHaveBeenCalled();
    },
  );

  it("rejects an unsafe pagination cursor", async () => {
    const response = await call("GET", "api/v1/employees", { query: "after=a%2Fb" });
    expect(response.status).toBe(400);
  });
});

describe("proxy request bodies", () => {
  it("forwards the JSON body for approved writes", async () => {
    const payload = JSON.stringify({ employee_id: "E1", full_name: "A Name" });
    await call("POST", "api/v1/employees", { body: payload });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect((init as RequestInit).body).toBe(payload);
    expect((init as RequestInit).headers).toMatchObject({
      "content-type": "application/json",
    });
  });

  it("never sends a body for checkout, even if one is supplied", async () => {
    await call("POST", "api/v1/attendance/EMP-1/checkout", {
      body: JSON.stringify({ occurred_at: "2026-01-01T00:00:00Z" }),
    });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect((init as RequestInit).body).toBeUndefined();
  });

  it("never sends a body for reads", async () => {
    await call("GET", "api/v1/employees/EMP-1");

    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect((init as RequestInit).body).toBeUndefined();
  });

  it("rejects an oversized body", async () => {
    const response = await call("POST", "api/v1/employees", {
      body: JSON.stringify({ full_name: "x".repeat(5000) }),
    });

    expect(response.status).toBe(413);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("proxy upstream behaviour", () => {
  it("preserves an upstream error status and envelope", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        {
          error: {
            code: "CHECKOUT_REJECTED",
            message: "The check-out was refused.",
            reason: "CHECKOUT_COOLDOWN",
          },
        },
        409,
      ),
    );

    const response = await call("POST", "api/v1/attendance/EMP-1/checkout");

    expect(response.status).toBe(409);
    const body = await bodyOf(response);
    expect(body.error).toMatchObject({ code: "CHECKOUT_REJECTED", reason: "CHECKOUT_COOLDOWN" });
  });

  it("does not follow a redirect from the backend", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(null, { status: 302, headers: { location: "http://evil.test/" } }),
    );

    const response = await call("GET", "api/v1/health");

    expect(response.status).toBe(502);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "BACKEND_REDIRECT_REFUSED",
    });
    expect(fetchMock.mock.calls[0]?.[1]?.redirect).toBe("manual");
  });

  it("returns a sanitized gateway error when the backend is unreachable", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("connect ECONNREFUSED 127.0.0.1:8000"));

    const response = await call("GET", "api/v1/health");
    const text = JSON.stringify(await bodyOf(response));

    expect(response.status).toBe(502);
    expect(text).toContain("BACKEND_UNAVAILABLE");
    expect(text).not.toContain("ECONNREFUSED");
    expect(text).not.toContain(BACKEND);
  });

  it("returns 504 when the backend times out", async () => {
    const timeout = new Error("timed out");
    timeout.name = "TimeoutError";
    fetchMock.mockRejectedValueOnce(timeout);

    const response = await call("GET", "api/v1/health");

    expect(response.status).toBe(504);
    expect((await bodyOf(response)).error).toMatchObject({ code: "BACKEND_TIMEOUT" });
  });

  it("never caches authenticated operational data", async () => {
    const response = await call("GET", "api/v1/attendance");
    expect(response.headers.get("cache-control")).toBe("no-store");
  });
});

describe("proxy configuration", () => {
  it("refuses to run without a configured backend", async () => {
    vi.stubEnv("BACKEND_BASE_URL", "");

    const response = await call("GET", "api/v1/health");

    expect(response.status).toBe(503);
    expect((await bodyOf(response)).error).toMatchObject({ code: "BACKEND_NOT_CONFIGURED" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it.each([
    "not a url",
    "ftp://backend.test",
    "http://user:pass@backend.test",
    "http://backend.test/api",
    "http://backend.test/?x=1",
    "http://backend.test/#frag",
  ])("rejects the configured value %s", async (value) => {
    vi.stubEnv("BACKEND_BASE_URL", value);

    const response = await call("GET", "api/v1/health");

    expect(response.status).toBe(503);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "BACKEND_CONFIGURATION_INVALID",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("never returns the configured backend origin to the client", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("boom"));

    const response = await call("GET", "api/v1/employees");
    const text = await response.text();

    expect(text).not.toContain(BACKEND);
    expect(text).not.toContain("stack");
  });
});

describe("proxy login route (P5.4.5)", () => {
  const ORIGIN = "https://attendance.test.invalid";
  const payload = JSON.stringify({ username: "ada", password: "secret-value" });

  it("allows only POST /api/v1/auth/login and forwards its JSON body", async () => {
    await call("POST", "api/v1/auth/login", {
      body: payload,
      headers: { origin: ORIGIN },
    });

    const [url, init] = fetchMock.mock.calls[0] ?? [];
    expect(String(url)).toBe(`${BACKEND}/api/v1/auth/login`);
    expect((init as RequestInit).body).toBe(payload);
    expect((init as RequestInit).headers).toMatchObject({
      "content-type": "application/json",
    });

    const refused = await call("GET", "api/v1/auth/login");
    expect(refused.status).toBe(405);
  });

  it("forwards the browser Origin unchanged for login only", async () => {
    await call("POST", "api/v1/auth/login", {
      body: payload,
      headers: { origin: ORIGIN },
    });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect((init as RequestInit).headers).toMatchObject({ origin: ORIGIN });
  });

  it("never synthesizes an Origin when the browser sent none", async () => {
    await call("POST", "api/v1/auth/login", { body: payload });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    const headers = (init as RequestInit).headers as Record<string, string>;
    expect(headers.origin).toBeUndefined();
  });

  it("does not forward Origin for the business reads", async () => {
    for (const path of [
      "api/v1/employees",
      "api/v1/employees/EMP-1",
      "api/v1/attendance",
    ]) {
      await call("GET", path, { headers: { origin: ORIGIN } });
    }

    expect(fetchMock).toHaveBeenCalledTimes(3);
    for (const call of fetchMock.mock.calls) {
      const headers = (call[1] as RequestInit).headers as Record<string, string>;
      expect(headers.origin).toBeUndefined();
    }
  });

  it("never forwards arbitrary client headers", async () => {
    await call("POST", "api/v1/auth/login", {
      body: payload,
      headers: {
        origin: ORIGIN,
        authorization: "Bearer client-token",
        cookie: "va_session=client-value",
        "x-forwarded-host": "attendance.test.invalid",
        "x-forwarded-proto": "https",
      },
    });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    const headers = (init as RequestInit).headers as Record<string, string>;
    expect(Object.keys(headers).sort()).toEqual(["accept", "content-type", "origin"]);
    expect(JSON.stringify(headers)).not.toContain("client-token");
    expect(JSON.stringify(headers)).not.toContain("client-value");
  });

  it("preserves the backend session cookie for the browser", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ user: { user_id: "u1" } }), {
        status: 200,
        headers: {
          "content-type": "application/json",
          "set-cookie":
            "va_session=session-token-value; HttpOnly; Path=/api/v1; SameSite=lax; Max-Age=43200",
        },
      }),
    );

    const response = await call("POST", "api/v1/auth/login", {
      body: payload,
      headers: { origin: ORIGIN },
    });

    expect(response.status).toBe(200);
    const cookie = response.headers.get("set-cookie") ?? "";
    expect(cookie).toContain("va_session=session-token-value");
    expect(cookie).toContain("Path=/api/v1");
    expect(cookie).toContain("HttpOnly");
    expect(cookie.toLowerCase()).toContain("samesite=lax");
    expect(cookie).toContain("Max-Age=43200");
    expect(cookie.toLowerCase()).not.toContain("domain=");
    // The cookie stays an HTTP header; it is never promoted into the body.
    expect(await response.text()).not.toContain("session-token-value");
  });

  it("simulates opaque token values byte-for-byte, never comma-joined", async () => {
    const value = "abc-DEF_123.xyz";
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ user: { user_id: "u1" } }), {
        status: 200,
        headers: {
          "content-type": "application/json",
          "set-cookie": `va_session=${value}; HttpOnly; Path=/api/v1`,
        },
      }),
    );

    const response = await call("POST", "api/v1/auth/login", {
      body: payload,
      headers: { origin: ORIGIN },
    });

    expect(response.headers.get("set-cookie")).toContain(`va_session=${value};`);
  });
});

describe("proxy /me route (P5.4.8)", () => {
  const USER = {
    user_id: "user-1",
    username: "ada",
    role: "Admin",
    is_active: true,
  };

  it("allows only GET /api/v1/auth/me against the right upstream URL", async () => {
    fetchMock.mockResolvedValueOnce(upstreamJson(USER));

    const response = await call("GET", "api/v1/auth/me");

    expect(response.status).toBe(200);
    expect(fetchMock.mock.calls[0]?.[0]).toBe(`${BACKEND}/api/v1/auth/me`);
    expect((fetchMock.mock.calls[0]?.[1] as RequestInit).method).toBe("GET");
    expect(await bodyOf(response)).toEqual(USER);

    const refused = await call("POST", "api/v1/auth/me");
    expect(refused.status).toBe(405);
  });

  it("forwards only the va_session cookie", async () => {
    fetchMock.mockResolvedValueOnce(upstreamJson(USER));

    await call("GET", "api/v1/auth/me", {
      headers: {
        cookie: "theme=dark; va_session=the-token; other=value",
        authorization: "Bearer client-token",
        "x-user-id": "user-2",
        "x-role": "Admin",
      },
    });

    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.cookie).toBe("va_session=the-token");
    expect(Object.keys(headers).sort()).toEqual(["accept", "cookie"]);
    expect(JSON.stringify(headers)).not.toContain("dark");
    expect(JSON.stringify(headers)).not.toContain("client-token");
  });

  it("sends no cookie at all when the browser has none", async () => {
    fetchMock.mockResolvedValueOnce(upstreamJson(USER));
    await call("GET", "api/v1/auth/me");

    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.cookie).toBeUndefined();
  });

  it.each(["va_session=a; va_session=b", "va_session=", "va_session=bad value"
  ])("ignores a malformed session cookie (%s)", async (cookie) => {
    fetchMock.mockResolvedValueOnce(upstreamJson(USER));
    await call("GET", "api/v1/auth/me", { headers: { cookie } });

    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.cookie).toBeUndefined();
  });

  it("preserves a 401 without inventing a body or a cookie", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        { error: { code: "AUTHENTICATION_REQUIRED", message: "Authentication is required." } },
        401,
      ),
    );

    const response = await call("GET", "api/v1/auth/me", {
      headers: { cookie: "va_session=unknown" },
    });

    expect(response.status).toBe(401);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "AUTHENTICATION_REQUIRED",
    });
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  it("preserves a sanitized 503", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        {
          error: {
            code: "DATABASE_UNAVAILABLE",
            message: "Database is temporarily unavailable.",
          },
        },
        503,
      ),
    );

    const response = await call("GET", "api/v1/auth/me");
    expect(response.status).toBe(503);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "DATABASE_UNAVAILABLE",
    });
  });

  it("never lets a client-supplied identity override the backend answer", async () => {
    fetchMock.mockResolvedValueOnce(upstreamJson(USER));

    const response = await call("GET", "api/v1/auth/me", {
      headers: { "x-user-id": "admin-1" },
      query: "user_id=admin-1&role=Admin",
    });

    // A query is refused outright on this route rather than forwarded.
    expect(response.status).toBe(400);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("proxy logout route (P5.4.8)", () => {
  const ORIGIN = "https://attendance.test.invalid";

  it("allows only POST /api/v1/auth/logout", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));

    const response = await call("POST", "api/v1/auth/logout", {
      headers: { origin: ORIGIN, cookie: "theme=dark; va_session=abc" },
    });

    expect(response.status).toBe(204);
    expect(fetchMock.mock.calls[0]?.[0]).toBe(`${BACKEND}/api/v1/auth/logout`);
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(init.headers).toMatchObject({ origin: ORIGIN, cookie: "va_session=abc" });
    expect(Object.keys(init.headers as Record<string, string>).sort()).toEqual([
      "accept",
      "cookie",
      "origin",
    ]);

    const refused = await call("GET", "api/v1/auth/logout");
    expect(refused.status).toBe(405);
  });

  it("keeps a 204 bodyless and preserves the cookie-clearing header", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(null, {
        status: 204,
        headers: {
          "set-cookie":
            'va_session=""; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Path=/api/v1; HttpOnly; SameSite=lax',
        },
      }),
    );

    const response = await call("POST", "api/v1/auth/logout", {
      headers: { origin: ORIGIN, cookie: "va_session=abc" },
    });

    expect(response.status).toBe(204);
    expect(await response.text()).toBe("");
    const cookie = response.headers.get("set-cookie") ?? "";
    expect(cookie).toContain("va_session=");
    expect(cookie).toContain("Max-Age=0");
    expect(cookie).toContain("Path=/api/v1");
    expect(cookie).toContain("HttpOnly");
    expect(cookie.toLowerCase()).toContain("samesite=lax");
    expect(cookie).toContain("Thu, 01 Jan 1970 00:00:00 GMT");
    expect(cookie.toLowerCase()).not.toContain("domain=");
  });

  it("preserves 403 and 503 without clearing the cookie", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        { error: { code: "ORIGIN_NOT_ALLOWED", message: "The request origin is not allowed." } },
        403,
      ),
    );
    const forbidden = await call("POST", "api/v1/auth/logout", {
      headers: { origin: "https://evil.test", cookie: "va_session=abc" },
    });
    expect(forbidden.status).toBe(403);
    expect(forbidden.headers.get("set-cookie")).toBeNull();

    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        {
          error: {
            code: "DATABASE_UNAVAILABLE",
            message: "Database is temporarily unavailable.",
          },
        },
        503,
      ),
    );
    const unavailable = await call("POST", "api/v1/auth/logout", {
      headers: { origin: ORIGIN, cookie: "va_session=abc" },
    });
    expect(unavailable.status).toBe(503);
    expect(unavailable.headers.get("set-cookie")).toBeNull();
  });

  it("never reports a failed upstream request as a successful logout", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("connect ECONNREFUSED"));

    const response = await call("POST", "api/v1/auth/logout", {
      headers: { origin: ORIGIN, cookie: "va_session=abc" },
    });

    expect(response.status).toBe(502);
    expect((await bodyOf(response)).error).toMatchObject({
      code: "BACKEND_UNAVAILABLE",
    });
    expect(response.headers.get("set-cookie")).toBeNull();
  });

  it("does not forward a body for logout", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));

    await call("POST", "api/v1/auth/logout", {
      body: JSON.stringify({ session_token: "should-not-be-sent" }),
      headers: { origin: ORIGIN, cookie: "va_session=abc" },
    });

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(init.body).toBeUndefined();
  });
});

describe("proxy session cookie forwarding (CP6b-R)", () => {
  const TOKEN_COOKIE = "va_session=the-token";
  const browserHeaders = {
    cookie: "theme=dark; va_session=the-token; tracking=1",
    authorization: "Bearer client-token",
    "x-user-id": "admin-1",
    "x-forwarded-host": "attendance.test.invalid",
  };

  const authenticated: ReadonlyArray<{
    method: "GET" | "POST" | "PATCH";
    path: string;
    body?: string;
  }> = [
    {
      method: "POST",
      path: "api/v1/employees",
      body: JSON.stringify({ employee_id: "E1", full_name: "A Name" }),
    },
    { method: "GET", path: "api/v1/employees" },
    { method: "GET", path: "api/v1/employees/EMP-1" },
    {
      method: "PATCH",
      path: "api/v1/employees/EMP-1",
      body: JSON.stringify({ full_name: "New Name" }),
    },
    { method: "POST", path: "api/v1/employees/EMP-1/deactivate" },
    { method: "GET", path: "api/v1/attendance" },
    { method: "POST", path: "api/v1/attendance/EMP-1/check-in" },
    { method: "POST", path: "api/v1/attendance/EMP-1/checkout" },
  ];

  it.each(authenticated)(
    "forwards the session cookie for $method /$path",
    async (entry) => {
      await call(entry.method, entry.path, {
        body: entry.body,
        headers: browserHeaders,
      });

      const [url, init] = fetchMock.mock.calls[0] ?? [];
      const request = init as RequestInit;
      const headers = request.headers as Record<string, string>;

      expect(String(url)).toBe(`${BACKEND}/${entry.path}`);
      expect(request.method).toBe(entry.method);
      expect(headers.cookie).toBe(TOKEN_COOKIE);
      // Exactly one credential, and nothing else the browser sent.
      expect(Object.keys(headers).sort()).toEqual(
        entry.body === undefined
          ? ["accept", "cookie"]
          : ["accept", "content-type", "cookie"],
      );
      expect(JSON.stringify(headers)).not.toContain("client-token");
      expect(JSON.stringify(headers)).not.toContain("admin-1");
      expect(JSON.stringify(headers)).not.toContain("attendance.test.invalid");
      expect(JSON.stringify(headers)).not.toContain("dark");
      expect(JSON.stringify(headers)).not.toContain("tracking");
    },
  );

  it("keeps the JSON body intact while forwarding the cookie", async () => {
    const payload = JSON.stringify({ employee_id: "E1", full_name: "A Name" });
    await call("POST", "api/v1/employees", {
      body: payload,
      headers: browserHeaders,
    });

    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(request.body).toBe(payload);
    expect((request.headers as Record<string, string>).cookie).toBe(TOKEN_COOKIE);
  });

  it("sends no cookie at all when the browser has none, and preserves the 401", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        {
          error: {
            code: "AUTHENTICATION_REQUIRED",
            message: "Authentication is required.",
          },
        },
        401,
      ),
    );

    const response = await call("GET", "api/v1/employees", {
      headers: { cookie: "theme=dark" },
    });

    expect(response.status).toBe(401);
    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.cookie).toBeUndefined();
    expect((await bodyOf(response)).error).toMatchObject({
      code: "AUTHENTICATION_REQUIRED",
    });
  });

  it("preserves a backend 403 unchanged", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson(
        { error: { code: "FORBIDDEN", message: "Insufficient permission." } },
        403,
      ),
    );

    const response = await call("POST", "api/v1/employees/EMP-1/deactivate", {
      headers: browserHeaders,
    });

    expect(response.status).toBe(403);
    expect((await bodyOf(response)).error).toMatchObject({ code: "FORBIDDEN" });
  });

  it.each([
    "va_session=a; va_session=b",
    "va_session=",
    "va_session=bad value",
  ])(
    "ignores a malformed session cookie (%s) instead of treating it as a session",
    async (cookie) => {
      await call("GET", "api/v1/employees/EMP-1", { headers: { cookie } });

      const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
        .headers as Record<string, string>;
      expect(headers.cookie).toBeUndefined();
    },
  );

  it("does not forward the cookie to the public health route", async () => {
    await call("GET", "api/v1/health", { headers: browserHeaders });

    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.cookie).toBeUndefined();
    expect(Object.keys(headers).sort()).toEqual(["accept"]);
  });

  it("never forwards the cookie to an unapproved route or method", async () => {
    expect((await call("GET", "api/v1/admin", { headers: browserHeaders })).status).toBe(404);
    // An unapproved shape has no rule at all; an approved path with the wrong
    // method is refused as 405 before any cookie could be attached.
    expect(
      (await call("PATCH", "api/v1/attendance/EMP-1", { headers: browserHeaders })).status,
    ).toBe(404);
    expect(
      (await call("GET", "api/v1/employees/EMP-1/deactivate", { headers: browserHeaders })).status,
    ).toBe(405);
    // No self-recursion: the BFF prefix cannot be re-entered as a backend path.
    expect(
      (await call("GET", "api/v1/backend/api/v1/employees", { headers: browserHeaders })).status,
    ).toBe(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("never returns the session cookie in the response body or headers", async () => {
    fetchMock.mockResolvedValueOnce(
      upstreamJson({ employees: [], count: 0, limit: 100, next_after: null }),
    );

    const response = await call("GET", "api/v1/employees", {
      headers: browserHeaders,
    });

    expect(await response.text()).not.toContain("the-token");
    expect(response.headers.get("set-cookie")).toBeNull();
    expect(response.headers.get("cache-control")).toBe("no-store");
  });

  it("keeps the business BFF inside the session cookie's Path=/api/v1 scope", () => {
    // The regression pin for CP6b: a prefix outside `/api/v1` would never
    // receive the browser's cookie, and every business call would be a 401.
    expect(PROXY_PREFIX).toBe("/api/v1/backend");
    expect(buildProxyUrl("/api/v1/employees")).toBe(
      "/api/v1/backend/api/v1/employees",
    );
  });
});

describe("proxy Origin forwarding for authenticated mutations (CP6b-R2)", () => {
  const ORIGIN = "https://attendance.test.invalid";

  const mutations: ReadonlyArray<{
    method: "POST" | "PATCH";
    path: string;
    body?: string;
  }> = [
    {
      method: "POST",
      path: "api/v1/employees",
      body: JSON.stringify({ employee_id: "E1", full_name: "A Name" }),
    },
    {
      method: "PATCH",
      path: "api/v1/employees/EMP-1",
      body: JSON.stringify({ full_name: "New Name" }),
    },
    { method: "POST", path: "api/v1/employees/EMP-1/deactivate" },
    { method: "POST", path: "api/v1/attendance/EMP-1/check-in" },
    { method: "POST", path: "api/v1/attendance/EMP-1/checkout" },
  ];

  it.each(mutations)(
    "forwards the browser Origin unchanged for $method /$path",
    async (entry) => {
      await call(entry.method, entry.path, {
        body: entry.body,
        headers: { origin: ORIGIN, cookie: "va_session=the-token" },
      });

      const [, init] = fetchMock.mock.calls[0] ?? [];
      const headers = (init as RequestInit).headers as Record<string, string>;
      // The backend's trusted-origin guard reads this exact value.
      expect(headers.origin).toBe(ORIGIN);
      expect(headers.cookie).toBe("va_session=the-token");
      expect(Object.keys(headers).sort()).toEqual(
        entry.body === undefined
          ? ["accept", "cookie", "origin"]
          : ["accept", "content-type", "cookie", "origin"],
      );
    },
  );

  it.each(mutations)(
    "never synthesizes an Origin for $method /$path when the browser sent none",
    async (entry) => {
      await call(entry.method, entry.path, {
        body: entry.body,
        headers: { cookie: "va_session=the-token" },
      });

      const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
        .headers as Record<string, string>;
      // Absent stays absent: the backend must fail closed, not be helped.
      expect(headers.origin).toBeUndefined();
      expect(headers.cookie).toBe("va_session=the-token");
    },
  );

  it("forwards an untrusted Origin as-is so the backend can refuse it", async () => {
    await call("POST", "api/v1/employees/EMP-1/deactivate", {
      headers: { origin: "https://evil.test", cookie: "va_session=the-token" },
    });

    const headers = (fetchMock.mock.calls[0]?.[1] as RequestInit)
      .headers as Record<string, string>;
    expect(headers.origin).toBe("https://evil.test");
  });

  it("never forwards Origin to an unapproved route, even with a cookie", async () => {
    const response = await call("POST", "api/v1/admin", {
      headers: { origin: ORIGIN, cookie: "va_session=the-token" },
    });

    expect(response.status).toBe(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
