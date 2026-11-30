/** Cliente del portal de candidatos: sesión, llamadas al proxy y arranque del flujo OAuth. */

const TOKEN_KEY = "nexova_candidate_token";
const FLOW_KEY = "nexova_linkedin_intent";
const FLASH_KEY = "nexova_candidate_flash";
export const CALLBACK_PATH = "/auth/callback/linkedin";

const GENERIC_ERROR = "Algo ha ido mal. Inténtalo de nuevo; si el problema continúa, contacta con soporte.";
const CONNECTION_ERROR = "No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.";

export type Intent = "login" | "link";

export interface LinkedProvider {
  provider: string;
  email_at_link_time: string;
  linked_at: string;
}

export interface FederatedStatus {
  has_password: boolean;
  providers: LinkedProvider[];
}

export interface Candidate {
  email: string;
  profile: { name: string | null };
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export const getToken = (): string | null => window.localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string): void => window.localStorage.setItem(TOKEN_KEY, token);
export const clearToken = (): void => window.localStorage.removeItem(TOKEN_KEY);

/** Aviso de un solo uso que se muestra en la siguiente pantalla (p. ej. «LinkedIn vinculado»). */
export const setFlash = (message: string): void => window.sessionStorage.setItem(FLASH_KEY, message);
export function takeFlash(): string | null {
  const message = window.sessionStorage.getItem(FLASH_KEY);
  window.sessionStorage.removeItem(FLASH_KEY);
  return message;
}

export function takeIntent(): Intent | null {
  const intent = window.sessionStorage.getItem(FLOW_KEY);
  window.sessionStorage.removeItem(FLOW_KEY);
  return intent === "login" || intent === "link" ? intent : null;
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR;
}

/** El `detail` del servidor solo se muestra en errores 4xx y 502/503 propios; el resto, genérico. */
function readableDetail(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (Array.isArray(detail)) return "Revisa los campos del formulario.";
  const readable = (status < 500 || status === 502 || status === 503) && typeof detail === "string";
  return readable ? (detail as string) : GENERIC_ERROR;
}

async function request(path: string, method: "GET" | "POST" | "DELETE", body?: object): Promise<unknown> {
  const token = getToken();
  let response: Response;
  try {
    response = await fetch(`/api/candidate/${path}`, {
      method,
      headers: {
        ...(body ? { "content-type": "application/json" } : {}),
        ...(token ? { authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, CONNECTION_ERROR);
  }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, readableDetail(response.status, data));
  if (typeof data !== "object" || data === null) throw new ApiError(response.status, GENERIC_ERROR);
  return data;
}

function text(data: unknown, key: string): string {
  const value = (data as Record<string, unknown>)[key];
  if (typeof value !== "string") throw new ApiError(0, GENERIC_ERROR);
  return value;
}

function federatedStatus(data: unknown): FederatedStatus {
  const status = data as Partial<FederatedStatus>;
  if (typeof status.has_password !== "boolean" || !Array.isArray(status.providers)) {
    throw new ApiError(0, GENERIC_ERROR);
  }
  return { has_password: status.has_password, providers: status.providers };
}

export async function login(email: string, password: string): Promise<void> {
  clearToken();
  setToken(text(await request("login", "POST", { email, password }), "access_token"));
}

export async function register(name: string, email: string, password: string): Promise<void> {
  await request("register", "POST", { name: name || null, email, password });
  await login(email, password);
}

export async function me(): Promise<Candidate> {
  const data = await request("me", "GET");
  text(data, "email");
  return data as Candidate;
}

export async function forgotPassword(email: string): Promise<string> {
  return text(await request("forgot-password", "POST", { email }), "detail");
}

export async function resetPassword(token: string, newPassword: string): Promise<string> {
  return text(await request("reset-password", "POST", { token, new_password: newPassword }), "detail");
}

export async function getFederatedStatus(): Promise<FederatedStatus> {
  return federatedStatus(await request("federated", "GET"));
}

export async function unlinkLinkedIn(): Promise<FederatedStatus> {
  return federatedStatus(await request("federated/linkedin", "DELETE"));
}

/** Pide el `state` a la API y envía el navegador a LinkedIn. */
export async function startLinkedIn(intent: Intent): Promise<void> {
  if (intent === "login") clearToken();
  const redirectUri = `${window.location.origin}${CALLBACK_PATH}`;
  const data = await request(`linkedin/${intent}/start`, "POST", { redirect_uri: redirectUri });
  const url = text(data, "authorization_url");
  window.sessionStorage.setItem(FLOW_KEY, intent);
  window.location.assign(url);
}

export async function completeLinkedIn(intent: Intent, code: string, state: string): Promise<void> {
  const redirectUri = `${window.location.origin}${CALLBACK_PATH}`;
  const data = await request(`linkedin/${intent}/callback`, "POST", { code, state, redirect_uri: redirectUri });
  if (intent === "login") setToken(text(data, "access_token"));
  else federatedStatus(data);
}
