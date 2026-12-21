export type Status = "ok" | "attention" | "critical";
export interface Summary { id: number; name: string; budget_hours: number; spent_hours: number; consumed_pct: number; status: Status; end_date: string }
export interface Burn {
  project_id: number; project: string; discipline: string; budget_hours: number; spent_hours: number;
  consumed_pct: number; weekly_rate: number; depletion_date: string | null; project_end: string;
  overrun_risk: boolean; status: Status; reason?: string;
}
export interface Over { person: string; week: string; hours: number; capacity: number; excess: number }
export interface ImportResult { imported: number; errors: string[] }

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`/api${path}`);
  if (!r.ok) throw new Error(`Falha ao consultar a API (${r.status})`);
  return r.json();
}

export const api = {
  projects: (d: string) => get<Summary[]>(`/projects?as_of=${d}`),
  burn: (id: number, d: string) => get<Burn[]>(`/projects/${id}/burn?as_of=${d}`),
  alerts: (d: string) => get<Burn[]>(`/alerts?as_of=${d}`),
  overallocation: (d: string) => get<Over[]>(`/overallocation?as_of=${d}`),
  async upload(kind: "budgets" | "time-entries", file: File): Promise<ImportResult> {
    const body = new FormData();
    body.append("file", file);
    const r = await fetch(`/api/import/${kind}`, { method: "POST", body });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail ?? "Não foi possível importar o arquivo");
    return data;
  },
};
