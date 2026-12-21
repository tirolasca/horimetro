import { useState, type FormEvent } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faPen, faPlus, faTrash } from "@fortawesome/free-solid-svg-icons";
import { api, type ProjectFull } from "../api";
import { useAuth } from "../auth";
import { Empty, Field, Modal, Notice, Spinner, errMsg, useLoad } from "../components/ui";
import { fmtDate, nf } from "../format";
import { faDiagramProject } from "@fortawesome/free-solid-svg-icons";

function ProjectForm({ initial, onClose, onSaved }: { initial?: ProjectFull; onClose: () => void; onSaved: () => void }) {
  const [name, setName] = useState(initial?.name ?? "");
  const [start, setStart] = useState(initial?.start_date ?? "");
  const [end, setEnd] = useState(initial?.end_date ?? "");
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const body = { name, start_date: start, end_date: end };
      if (initial) await api.updateProject(initial.id, body); else await api.createProject(body);
      onSaved();
      onClose();
    } catch (err) { setError(errMsg(err)); }
  };

  return (
    <Modal title={initial ? "Editar projeto" : "Novo projeto"} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Nome"><input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required /></Field>
        <div className="two">
          <Field label="Início"><input type="date" value={start} onChange={(e) => setStart(e.target.value)} required /></Field>
          <Field label="Fim"><input type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} required /></Field>
        </div>
        {error && <Notice kind="error">{error}</Notice>}
        <button className="btn primary">Salvar</button>
      </form>
    </Modal>
  );
}

function Budgets({ project, onChange }: { project: ProjectFull; onChange: () => void }) {
  const { can } = useAuth();
  const [discipline, setDiscipline] = useState("");
  const [hours, setHours] = useState("");
  const [error, setError] = useState<string | null>(null);

  const run = async (fn: () => Promise<unknown>) => {
    try { await fn(); setError(null); onChange(); } catch (err) { setError(errMsg(err)); }
  };
  const save = (e: FormEvent) => {
    e.preventDefault();
    run(async () => { await api.putBudget(project.id, discipline.trim(), Number(hours.replace(",", "."))); setDiscipline(""); setHours(""); });
  };

  return (
    <div className="budgets">
      {error && <Notice kind="error">{error}</Notice>}
      <table className="table">
        <thead><tr><th>Disciplina</th><th className="num">Horas orçadas</th><th /></tr></thead>
        <tbody>
          {project.budgets.length === 0 && <tr><td colSpan={3} className="muted">Nenhuma disciplina orçada.</td></tr>}
          {project.budgets.map((b) => (
            <tr key={b.discipline}>
              <td>{b.discipline}</td><td className="num">{nf.format(b.budget_hours)}</td>
              <td className="actions">{can("manager") && (
                <button className="icon-btn danger" aria-label={`Remover ${b.discipline}`}
                  onClick={() => window.confirm(`Remover a disciplina ${b.discipline}?`) && run(() => api.deleteBudget(project.id, b.discipline))}>
                  <FontAwesomeIcon icon={faTrash} /></button>)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {can("manager") && (
        <form className="inline-form" onSubmit={save}>
          <input placeholder="Disciplina" value={discipline} onChange={(e) => setDiscipline(e.target.value)} maxLength={80} required aria-label="Disciplina" />
          <input placeholder="Horas" inputMode="decimal" value={hours} onChange={(e) => setHours(e.target.value)} required aria-label="Horas orçadas" />
          <button className="btn"><FontAwesomeIcon icon={faPlus} /> Adicionar ou atualizar</button>
        </form>
      )}
    </div>
  );
}

export default function Projects() {
  const { can } = useAuth();
  const list = useLoad(() => api.summaries(new Date().toISOString().slice(0, 10)), []);
  const [openId, setOpenId] = useState<number | null>(null);
  const detail = useLoad(() => (openId ? api.project(openId) : Promise.resolve(null)), [openId]);
  const [form, setForm] = useState<ProjectFull | "new" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = () => { list.reload(); detail.reload(); };
  const remove = async (p: ProjectFull) => {
    if (!window.confirm(`Excluir o projeto "${p.name}" e TODOS os seus apontamentos? Esta ação não pode ser desfeita.`)) return;
    try { await api.deleteProject(p.id); setOpenId(null); refresh(); } catch (e) { setError(errMsg(e)); }
  };

  if (list.loading && !list.data) return <Spinner />;
  const projects = list.data ?? [];

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Projetos</h2>
        {can("manager") && <button className="btn primary" onClick={() => setForm("new")}><FontAwesomeIcon icon={faPlus} /> Novo projeto</button>}
      </div>
      {(list.error || error) && <Notice kind="error">{list.error ?? error}</Notice>}
      {projects.length === 0 && <Empty icon={faDiagramProject}>Nenhum projeto cadastrado.</Empty>}
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Projeto</th><th>Período</th><th className="num">Orçado (h)</th><th className="num">Realizado (h)</th><th className="num">%</th></tr></thead>
          <tbody>
            {projects.map((p) => (
              <tr key={p.id} className={p.id === openId ? "sel" : ""}>
                <td><button className="link" onClick={() => setOpenId(p.id === openId ? null : p.id)} aria-expanded={p.id === openId}><i className={`dot ${p.status}`} />{p.name}</button></td>
                <td>{fmtDate(p.start_date)} a {fmtDate(p.end_date)}</td>
                <td className="num">{nf.format(p.budget_hours)}</td><td className="num">{nf.format(p.spent_hours)}</td><td className="num">{p.consumed_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {openId && detail.data && (
        <div className="detail">
          <div className="panel-head">
            <h3>{detail.data.name}</h3>
            <div>
              {can("manager") && <button className="btn" onClick={() => setForm(detail.data)}><FontAwesomeIcon icon={faPen} /> Editar</button>}{" "}
              {can("admin") && <button className="btn danger" onClick={() => remove(detail.data!)}><FontAwesomeIcon icon={faTrash} /> Excluir</button>}
            </div>
          </div>
          <Budgets project={detail.data} onChange={refresh} />
        </div>
      )}
      {form && <ProjectForm initial={form === "new" ? undefined : form} onClose={() => setForm(null)} onSaved={refresh} />}
    </section>
  );
}
