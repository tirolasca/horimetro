import { useCallback, useEffect, useRef, useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faCalendarDay, faCircleCheck, faCloudArrowUp, faFileCsv, faFire, faGaugeHigh, faHourglassHalf,
  faPersonCircleExclamation, faRotate, faTriangleExclamation, faDiagramProject, faBellSlash,
} from "@fortawesome/free-solid-svg-icons";
import type { IconDefinition } from "@fortawesome/fontawesome-svg-core";
import { api, type Burn, type ImportResult, type Over, type Status, type Summary } from "./api";

const STATUS: Record<Status, { label: string; icon: IconDefinition }> = {
  ok: { label: "No prazo", icon: faCircleCheck },
  attention: { label: "Atenção", icon: faTriangleExclamation },
  critical: { label: "Crítico", icon: faFire },
};
const nf = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const fmtDate = (iso: string | null) => (iso ? new Date(iso + "T12:00:00").toLocaleDateString("pt-BR") : "sem ritmo");
const today = () => new Date().toISOString().slice(0, 10);

function Badge({ status }: { status: Status }) {
  return (
    <span className={`badge ${status}`}>
      <FontAwesomeIcon icon={STATUS[status].icon} /> {STATUS[status].label}
    </span>
  );
}

/** Horímetro: dígitos que rolam até o valor, é o ponto de destaque da tela. */
function Odometer({ value, digits = 5 }: { value: number; digits?: number }) {
  const text = String(Math.round(value)).padStart(digits, "0").slice(-digits);
  return (
    <div className="odometer" aria-label={`${nf.format(value)} horas`}>
      {text.split("").map((d, i) => (
        <span className="digit" key={i} aria-hidden>
          <span className="strip" style={{ transform: `translateY(-${Number(d)}em)`, transitionDelay: `${i * 120}ms` }}>
            {"0123456789".split("").map((n) => <span key={n}>{n}</span>)}
          </span>
        </span>
      ))}
      <span className="unit">h</span>
    </div>
  );
}

function Bar({ pct, status }: { pct: number; status: Status }) {
  const [w, setW] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setW(Math.min(pct, 100)));
    return () => cancelAnimationFrame(id);
  }, [pct]);
  return (
    <div className="bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
      <div className={`fill ${status}`} style={{ width: `${w}%` }} />
      {pct > 100 && <span className="over">+{Math.round(pct - 100)}%</span>}
    </div>
  );
}

function Drop({ label, hint, onFile }: { label: string; hint: string; onFile: (f: File) => void }) {
  const [hover, setHover] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <div
      className={`drop ${hover ? "hover" : ""}`}
      onClick={() => input.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setHover(true); }}
      onDragLeave={() => setHover(false)}
      onDrop={(e) => { e.preventDefault(); setHover(false); const f = e.dataTransfer.files[0]; if (f) onFile(f); }}
      role="button" tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
    >
      <FontAwesomeIcon icon={hover ? faCloudArrowUp : faFileCsv} size="2x" />
      <strong>{label}</strong>
      <span>{hint}</span>
      <input ref={input} type="file" accept=".csv" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
    </div>
  );
}

export default function App() {
  const [asOf, setAsOf] = useState(today());
  const [projects, setProjects] = useState<Summary[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [burn, setBurn] = useState<Burn[]>([]);
  const [alerts, setAlerts] = useState<Burn[]>([]);
  const [over, setOver] = useState<Over[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<{ name: string; res?: ImportResult; err?: string }[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [p, a, o] = await Promise.all([api.projects(asOf), api.alerts(asOf), api.overallocation()]);
      setProjects(p); setAlerts(a); setOver(o); setError(null);
      const id = p.find((x) => x.id === selected)?.id ?? p[0]?.id ?? null;
      setSelected(id);
      setBurn(id ? await api.burn(id, asOf) : []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erro inesperado");
    } finally {
      setLoading(false);
    }
  }, [asOf, selected]);

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [asOf]);

  const pick = async (id: number) => {
    setSelected(id);
    setBurn(await api.burn(id, asOf));
  };

  const send = async (kind: "budgets" | "time-entries", file: File) => {
    try {
      const res = await api.upload(kind, file);
      setResults((r) => [{ name: file.name, res }, ...r].slice(0, 4));
      await load();
    } catch (e) {
      setResults((r) => [{ name: file.name, err: e instanceof Error ? e.message : "Erro" }, ...r].slice(0, 4));
    }
  };

  const totalSpent = projects.reduce((s, p) => s + p.spent_hours, 0);
  const totalBudget = projects.reduce((s, p) => s + p.budget_hours, 0);
  const critical = alerts.filter((a) => a.status === "critical").length;
  const people = new Set(over.map((o) => o.person)).size;

  return (
    <div className="app">
      <header className="top">
        <div className="brand"><FontAwesomeIcon icon={faGaugeHigh} /> <span>Horímetro</span></div>
        <label className="date">
          <FontAwesomeIcon icon={faCalendarDay} />
          <input type="date" value={asOf} onChange={(e) => e.target.value && setAsOf(e.target.value)} aria-label="Data de referência" />
        </label>
        <button className="btn" onClick={load} disabled={loading}>
          <FontAwesomeIcon icon={faRotate} spin={loading} /> Atualizar
        </button>
      </header>

      {error && (
        <div className="notice error" role="alert">
          <FontAwesomeIcon icon={faTriangleExclamation} /> {error}. Confira se o backend está rodando em localhost:8000.
        </div>
      )}

      <section className="hero">
        <div>
          <p className="hero-label">Horas apontadas em todos os projetos</p>
          <Odometer value={totalSpent} />
          <p className="hero-sub">de {nf.format(totalBudget)} h orçadas, {totalBudget ? Math.round((totalSpent / totalBudget) * 100) : 0}% consumido</p>
        </div>
        <ul className="stats">
          <li><FontAwesomeIcon icon={faDiagramProject} /><b>{projects.length}</b> projetos ativos</li>
          <li className={critical ? "hot" : ""}><FontAwesomeIcon icon={faFire} /><b>{critical}</b> disciplinas críticas</li>
          <li className={people ? "warm" : ""}><FontAwesomeIcon icon={faPersonCircleExclamation} /><b>{people}</b> pessoas acima da capacidade</li>
        </ul>
      </section>

      <main className="grid">
        <section className="panel wide">
          <h2>Consumo por disciplina</h2>
          <div className="chips" role="tablist">
            {projects.map((p) => (
              <button key={p.id} role="tab" aria-selected={p.id === selected} className={`chip ${p.id === selected ? "on" : ""}`} onClick={() => pick(p.id)}>
                <i className={`dot ${p.status}`} /> {p.name}
              </button>
            ))}
          </div>
          {burn.length === 0 && !loading && (
            <p className="empty"><FontAwesomeIcon icon={faFileCsv} /> Nenhum dado ainda. Importe o orçamento e os apontamentos no painel ao lado.</p>
          )}
          <div className="rows">
            {burn.map((b) => (
              <article className="row" key={b.discipline}>
                <div className="row-head">
                  <h3>{b.discipline}</h3>
                  <Badge status={b.status} />
                </div>
                <Bar pct={b.consumed_pct} status={b.status} />
                <dl className="meta">
                  <div><dt>Realizado</dt><dd>{nf.format(b.spent_hours)} de {nf.format(b.budget_hours)} h ({b.consumed_pct}%)</dd></div>
                  <div><dt>Ritmo</dt><dd>{b.weekly_rate} h por semana</dd></div>
                  <div><dt><FontAwesomeIcon icon={faHourglassHalf} /> Esgota em</dt><dd className={b.overrun_risk ? "risk" : ""}>{fmtDate(b.depletion_date)}</dd></div>
                </dl>
              </article>
            ))}
          </div>
        </section>

        <aside className="panel">
          <h2>Alertas</h2>
          {alerts.length === 0 && <p className="empty"><FontAwesomeIcon icon={faBellSlash} /> Nenhum alerta nesta data.</p>}
          <ul className="list">
            {alerts.map((a) => (
              <li key={a.project_id + a.discipline} className={a.status}>
                <FontAwesomeIcon icon={STATUS[a.status].icon} className={a.status === "critical" ? "pulse" : ""} />
                <div><b>{a.discipline}</b> <small>{a.project}</small><br />{a.reason}</div>
              </li>
            ))}
          </ul>
        </aside>

        <aside className="panel">
          <h2>Superalocação</h2>
          {over.length === 0 && <p className="empty"><FontAwesomeIcon icon={faCircleCheck} /> Ninguém acima da capacidade.</p>}
          <ul className="list">
            {over.slice(-6).reverse().map((o) => (
              <li key={o.person + o.week}>
                <FontAwesomeIcon icon={faPersonCircleExclamation} />
                <div style={{ flex: 1 }}>
                  <b>{o.person}</b> <small>{o.week}</small>
                  <Bar pct={(o.hours / o.capacity) * 100} status="attention" />
                  <small>{o.hours} h de {o.capacity} h (+{o.excess} h)</small>
                </div>
              </li>
            ))}
          </ul>
        </aside>

        <section className="panel wide">
          <h2>Importar dados</h2>
          <div className="drops">
            <Drop label="Orçamento" hint="projeto, inicio, fim, disciplina, horas_orcadas" onFile={(f) => send("budgets", f)} />
            <Drop label="Apontamentos" hint="projeto, disciplina, pessoa, data, horas" onFile={(f) => send("time-entries", f)} />
          </div>
          {results.map((r, i) => (
            <div key={i} className={`notice ${r.err || r.res?.errors.length ? "error" : "success"}`}>
              <FontAwesomeIcon icon={r.err ? faTriangleExclamation : faCircleCheck} />
              <div>
                <b>{r.name}</b>: {r.err ?? `${r.res!.imported} linhas importadas`}
                {r.res?.errors.slice(0, 3).map((e) => <div key={e}><small>{e}</small></div>)}
                {r.res && r.res.errors.length > 3 && <small>e mais {r.res.errors.length - 3} erros</small>}
              </div>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
