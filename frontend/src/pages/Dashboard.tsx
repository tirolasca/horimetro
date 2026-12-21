import { useEffect, useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faBellSlash, faCircleCheck, faDiagramProject, faDownload, faFileCsv, faFire, faHourglassHalf, faPersonCircleExclamation, faTriangleExclamation } from "@fortawesome/free-solid-svg-icons";
import { api, type Burn } from "../api";
import { Badge, Bar, Empty, Notice, Odometer, Spinner, STATUS, errMsg, useLoad } from "../components/ui";
import { fmtDate, nf } from "../format";

export default function Dashboard({ asOf, onNavigate }: { asOf: string; onNavigate: (p: string) => void }) {
  const { data, error, loading } = useLoad(
    () => Promise.all([api.summaries(asOf), api.alerts(asOf), api.overallocation(asOf)]), [asOf]);
  const [selected, setSelected] = useState<number | null>(null);
  const [burn, setBurn] = useState<Burn[]>([]);
  const [burnError, setBurnError] = useState<string | null>(null);

  const projects = data?.[0] ?? [];
  const alerts = data?.[1] ?? [];
  const over = data?.[2] ?? [];
  const current = projects.find((p) => p.id === selected)?.id ?? projects[0]?.id ?? null;

  useEffect(() => {
    if (current === null) return;
    api.burn(current, asOf).then((b) => { setBurn(b); setBurnError(null); }, (e) => setBurnError(errMsg(e)));
  }, [current, asOf]);

  if (loading && !data) return <Spinner />;
  if (error) return <Notice kind="error">{error}. Confira se a API está no ar.</Notice>;

  const spent = projects.reduce((s, p) => s + p.spent_hours, 0);
  const budget = projects.reduce((s, p) => s + p.budget_hours, 0);
  const critical = alerts.filter((a) => a.status === "critical").length;
  const people = new Set(over.map((o) => o.person)).size;

  if (projects.length === 0) {
    return (
      <section className="panel">
        <Empty icon={faDiagramProject}>Nenhum projeto ainda.</Empty>
        <button className="btn primary" onClick={() => onNavigate("projetos")}>Criar projeto</button>{" "}
        <button className="btn" onClick={() => onNavigate("importar")}>Importar CSV</button>
      </section>
    );
  }

  return (
    <>
      <section className="hero">
        <div>
          <p className="hero-label">Horas apontadas em todos os projetos</p>
          <Odometer value={spent} />
          <p className="hero-sub">de {nf.format(budget)} h orçadas, {budget ? Math.round((spent / budget) * 100) : 0}% consumido</p>
        </div>
        <ul className="stats">
          <li><FontAwesomeIcon icon={faDiagramProject} /><b>{projects.length}</b> projetos</li>
          <li className={critical ? "hot" : ""}><FontAwesomeIcon icon={faFire} /><b>{critical}</b> disciplinas críticas</li>
          <li className={people ? "warm" : ""}><FontAwesomeIcon icon={faPersonCircleExclamation} /><b>{people}</b> pessoas acima da capacidade</li>
        </ul>
      </section>

      <div className="grid">
        <section className="panel wide">
          <div className="panel-head">
            <h2>Consumo por disciplina</h2>
            {current !== null && (
              <button className="btn" onClick={() => api.download(`/projects/${current}/burn.csv?as_of=${asOf}`, "consumo.csv")}>
                <FontAwesomeIcon icon={faDownload} /> Exportar CSV
              </button>
            )}
          </div>
          <div className="chips" role="group" aria-label="Projetos">
            {projects.map((p) => (
              <button key={p.id} aria-pressed={p.id === current} className={`chip ${p.id === current ? "on" : ""}`} onClick={() => setSelected(p.id)}>
                <i className={`dot ${p.status}`} /> {p.name}
              </button>
            ))}
          </div>
          {burnError && <Notice kind="error">{burnError}</Notice>}
          {burn.length === 0 && !burnError && <Empty icon={faFileCsv}>Este projeto ainda não tem disciplinas orçadas.</Empty>}
          <div className="rows">
            {burn.map((b) => (
              <article className="row" key={b.discipline}>
                <div className="row-head"><h3>{b.discipline}</h3><Badge status={b.status} /></div>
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
          {alerts.length === 0 && <Empty icon={faBellSlash}>Nenhum alerta nesta data.</Empty>}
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
          <div className="panel-head">
            <h2>Superalocação</h2>
            <button className="btn" onClick={() => api.download(`/overallocation.csv?as_of=${asOf}`, "superalocacao.csv")}><FontAwesomeIcon icon={faDownload} /> CSV</button>
          </div>
          {over.length === 0 && <Empty icon={faCircleCheck}>Ninguém acima da capacidade.</Empty>}
          <ul className="list">
            {over.slice(-6).reverse().map((o) => (
              <li key={o.person + o.week}>
                <FontAwesomeIcon icon={faTriangleExclamation} />
                <div style={{ flex: 1 }}>
                  <b>{o.person}</b> <small>{o.week}</small>
                  <Bar pct={(o.hours / o.capacity) * 100} status="attention" />
                  <small>{o.hours} h de {o.capacity} h (+{o.excess} h)</small>
                </div>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </>
  );
}
