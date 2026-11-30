/**
 * Proxy del portal de candidatos hacia la API (solo las rutas de `ROUTES`).
 *
 * En el flujo OAuth custodia el `browser_token` en una cookie HttpOnly: lo guarda al iniciar,
 * lo adjunta en el callback y nunca lo entrega al JavaScript de la página.
 */
import { cookies } from "next/headers";
import type { NextRequest } from "next/server";

const BACKEND_API_URL = process.env.BACKEND_API_URL ?? "http://127.0.0.1:8000";
const UNAVAILABLE_DETAIL = "El servicio no está disponible en este momento. Inténtalo de nuevo en unos minutos.";
const INVALID_STATE_DETAIL = "La solicitud de LinkedIn no es válida o ha caducado. Vuelve a intentarlo.";
const COOKIE_PATH = "/api/candidate";
const COOKIE_MAX_AGE_SECONDS = 600;

type OAuth = { intent: "login" | "link"; step: "start" | "callback" };
type Route = { target: string; oauth?: OAuth };

const ROUTES: Record<string, Route> = {
  "POST register": { target: "/auth/candidates/register" },
  "POST login": { target: "/auth/login" },
  "GET me": { target: "/auth/me" },
  "POST forgot-password": { target: "/auth/forgot-password" },
  "POST reset-password": { target: "/auth/reset-password" },
  "GET federated": { target: "/profiles/me/federated" },
  "DELETE federated/linkedin": { target: "/profiles/me/federated/linkedin" },
  "POST linkedin/login/start": {
    target: "/auth/linkedin/login/start",
    oauth: { intent: "login", step: "start" },
  },
  "POST linkedin/login/callback": {
    target: "/auth/linkedin/login/callback",
    oauth: { intent: "login", step: "callback" },
  },
  "POST linkedin/link/start": {
    target: "/profiles/me/federated/linkedin/start",
    oauth: { intent: "link", step: "start" },
  },
  "POST linkedin/link/callback": {
    target: "/profiles/me/federated/linkedin/callback",
    oauth: { intent: "link", step: "callback" },
  },
};

async function readObject(request: NextRequest): Promise<Record<string, unknown> | null> {
  try {
    const body: unknown = await request.json();
    return typeof body === "object" && body !== null && !Array.isArray(body)
      ? (body as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }): Promise<Response> {
  const { path } = await context.params;
  const key = `${request.method} ${path.join("/")}`;
  if (!Object.hasOwn(ROUTES, key)) {
    return Response.json({ detail: "No encontrado." }, { status: 404 });
  }
  const { target, oauth } = ROUTES[key];
  const cookieName = oauth ? `nexova_oauth_${oauth.intent}` : "";

  let body: string | undefined;
  if (request.method === "POST") {
    const payload = await readObject(request);
    if (payload === null) {
      return Response.json({ detail: "La petición no es válida." }, { status: 400 });
    }
    if (oauth?.step === "callback") {
      const jar = await cookies();
      const browserToken = jar.get(cookieName)?.value;
      jar.delete({ name: cookieName, path: COOKIE_PATH });
      if (!browserToken) {
        return Response.json({ detail: INVALID_STATE_DETAIL }, { status: 400 });
      }
      payload.browser_token = browserToken;
    }
    body = JSON.stringify(payload);
  }

  const authorization = request.headers.get("authorization");
  let backend: Response;
  try {
    backend = await fetch(`${BACKEND_API_URL}${target}`, {
      method: request.method,
      headers: {
        ...(body ? { "content-type": "application/json" } : {}),
        ...(authorization ? { authorization } : {}),
      },
      body,
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: UNAVAILABLE_DETAIL }, { status: 502 });
  }

  if (oauth?.step === "start" && backend.ok) {
    const { browser_token: browserToken, ...publicData } = (await backend.json()) as Record<string, unknown>;
    const jar = await cookies();
    jar.set(cookieName, String(browserToken), {
      httpOnly: true,
      sameSite: "lax",
      secure: request.nextUrl.protocol === "https:" || request.headers.get("x-forwarded-proto") === "https",
      path: COOKIE_PATH,
      maxAge: COOKIE_MAX_AGE_SECONDS,
    });
    return Response.json(publicData, { headers: { "cache-control": "no-store" } });
  }

  return new Response(await backend.text(), {
    status: backend.status,
    headers: {
      "content-type": backend.headers.get("content-type") ?? "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

export const GET = proxy;
export const POST = proxy;
export const DELETE = proxy;
