export type Status = "ok" | "attention" | "critical";
export type Role = "admin" | "manager" | "viewer";

export interface Me { id: number; name: string; email: string; role: Role; organization: string | null }
export interface Summary { id: number; name: string; budget_hours: number; spent_hours: number; consumed_pct: number; status: Status; start_date: string; end_date: string }
export interface Burn {
  project_id: number; project: string; discipline: string; budget_hours: number; spent_hours: number;
  consumed_pct: number; weekly_rate: number; depletion_date: string | null; project_end: string;
  overrun_risk: boolean; status: Status; reason?: string;
}
export interface Over { person: string; week: string; hours: number; capacity: number; excess: number }
export interface ImportResult { imported: number; errors: string[] }
export interface Budget { discipline: string; budget_hours: number }
export interface ProjectFull { id: number; name: string; start_date: string; end_date: string; budgets: Budget[] }
export interface Person { id: number; name: string; weekly_capacity: number }
export interface Entry { id: number; project_id: number; project: string; discipline: string; person: string; date: string; hours: number }
export interface AppUser { id: number; name: string; email: string; role: Role; is_active: boolean }
export interface AuditItem { id: number; at: string; user: string; action: string; entity: string; entity_id: string | null; detail: string | null }
export interface Page<T> { total: number; limit: number; offset: number; items: T[] }

const BASE = import.meta.env.VITE_API_URL ?? "/api";
const TOKEN_KEY = "horimetro.token";

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export const session = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (t: string) => sessionStorage.setItem(TOKEN_KEY, t),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

function detailOf(body: unknown, fallback: string): string {
  const d = (body as { detail?: unknown } | null)?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((e) => (e as { msg?: string }).msg ?? "").filter(Boolean).join("; ") || fallback;
  return fallback;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = session.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError("Não foi possível conectar à API", 0);
  }
  if (res.status === 401 && !path.startsWith("/auth/login")) window.dispatchEvent(new Event("auth:expired"));
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(detailOf(body, `Erro ${res.status}`), res.status);
  return body as T;
}

const json = (method: string, data: unknown): RequestInit => ({ method, body: JSON.stringify(data) });
const qs = (p: Record<string, string | number | undefined>) => {
  const q = new URLSearchParams();
  Object.entries(p).forEach(([k, v]) => v !== undefined && v !== "" && q.set(k, String(v)));
  const s = q.toString();
  return s ? `?${s}` : "";
};

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; user: Me }>("/auth/login", json("POST", { email, password })),
  me: () => request<Me>("/auth/me"),
  changePassword: (current_password: string, new_password: string) =>
    request<void>("/auth/password", json("POST", { current_password, new_password })),

  summaries: (d: string) => request<Summary[]>(`/projects?as_of=${d}`),
  burn: (id: number, d: string) => request<Burn[]>(`/projects/${id}/burn?as_of=${d}`),
  alerts: (d: string) => request<Burn[]>(`/alerts?as_of=${d}`),
  overallocation: (d: string) => request<Over[]>(`/overallocation?as_of=${d}`),

  project: (id: number) => request<ProjectFull>(`/projects/${id}`),
  createProject: (b: { name: string; start_date: string; end_date: string }) => request<ProjectFull>("/projects", json("POST", b)),
  updateProject: (id: number, b: Partial<{ name: string; start_date: string; end_date: string }>) => request<ProjectFull>(`/projects/${id}`, json("PATCH", b)),
  deleteProject: (id: number) => request<void>(`/projects/${id}`, { method: "DELETE" }),
  putBudget: (id: number, discipline: string, budget_hours: number) =>
    request<ProjectFull>(`/projects/${id}/budgets/${encodeURIComponent(discipline)}`, json("PUT", { budget_hours })),
  deleteBudget: (id: number, discipline: string) => request<void>(`/projects/${id}/budgets/${encodeURIComponent(discipline)}`, { method: "DELETE" }),

  people: () => request<Person[]>("/people"),
  updatePerson: (id: number, weekly_capacity: number) => request<Person>(`/people/${id}`, json("PATCH", { weekly_capacity })),

  entries: (p: { project_id?: number; person?: string; date_from?: string; date_to?: string; limit: number; offset: number }) =>
    request<Page<Entry>>(`/time-entries${qs(p)}`),
  createEntry: (b: { project_id: number; discipline: string; person: string; date: string; hours: number }) => request<Entry>("/time-entries", json("POST", b)),
  deleteEntry: (id: number) => request<void>(`/time-entries/${id}`, { method: "DELETE" }),

  users: () => request<AppUser[]>("/users"),
  createUser: (b: { name: string; email: string; password: string; role: Role }) => request<AppUser>("/users", json("POST", b)),
  updateUser: (id: number, b: Partial<{ name: string; role: Role; is_active: boolean; password: string }>) => request<AppUser>(`/users/${id}`, json("PATCH", b)),

  audit: (p: { entity?: string; limit: number; offset: number }) => request<Page<AuditItem>>(`/audit${qs(p)}`),

  upload(kind: "budgets" | "time-entries", file: File) {
    const body = new FormData();
    body.append("file", file);
    return request<ImportResult>(`/import/${kind}`, { method: "POST", body });
  },

  async download(path: string, filename: string) {
    const headers = new Headers();
    const token = session.get();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const res = await fetch(`${BASE}${path}`, { headers });
    if (!res.ok) throw new ApiError("Não foi possível gerar o arquivo", res.status);
    const url = URL.createObjectURL(await res.blob());
    const a = Object.assign(document.createElement("a"), { href: url, download: filename });
    a.click();
    URL.revokeObjectURL(url);
  },
};
