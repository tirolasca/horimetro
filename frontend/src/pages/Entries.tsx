import { useState, type FormEvent } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faChevronLeft, faChevronRight, faPlus, faTableList, faTrash } from "@fortawesome/free-solid-svg-icons";
import { api, type ProjectFull } from "../api";
import { useAuth } from "../auth";
import { Empty, Field, Modal, Notice, Spinner, errMsg, useLoad } from "../components/ui";
import { fmtDate } from "../format";

const PAGE = 25;

function EntryForm({ projects, onClose, onSaved }: { projects: { id: number; name: string }[]; onClose: () => void; onSaved: () => void }) {
  const [projectId, setProjectId] = useState(projects[0]?.id ?? 0);
  const detail = useLoad(() => (projectId ? api.project(projectId) : Promise.resolve<ProjectFull | null>(null)), [projectId]);
  const people = useLoad(() => api.people(), []);
  const [discipline, setDiscipline] = useState("");
  const [person, setPerson] = useState("");
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [hours, setHours] = useState("8");
  const [error, setError] = useState<string | null>(null);
  const disciplines = detail.data?.budgets.map((b) => b.discipline) ?? [];

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.createEntry({ project_id: projectId, discipline: discipline || disciplines[0], person, date, hours: Number(hours.replace(",", ".")) });
      onSaved();
      onClose();
    } catch (err) { setError(errMsg(err)); }
  };

  return (
    <Modal title="Novo apontamento" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Projeto">
          <select value={projectId} onChange={(e) => { setProjectId(Number(e.target.value)); setDiscipline(""); }}>
            {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </Field>
        <Field label="Disciplina">
          <select value={discipline || disciplines[0] || ""} onChange={(e) => setDiscipline(e.target.value)} required>
            {disciplines.map((d) => <option key={d}>{d}</option>)}
          </select>
        </Field>
        <Field label="Pessoa">
          <input list="people" value={person} onChange={(e) => setPerson(e.target.value)} maxLength={120} required />
          <datalist id="people">{people.data?.map((p) => <option key={p.id} value={p.name} />)}</datalist>
        </Field>
        <div className="two">
          <Field label="Data"><input type="date" value={date} onChange={(e) => setDate(e.target.value)} required /></Field>
          <Field label="Horas"><input inputMode="decimal" value={hours} onChange={(e) => setHours(e.target.value)} required /></Field>
        </div>
        <p className="muted small">Se já existir apontamento para a mesma pessoa, disciplina e data, as horas serão atualizadas.</p>
        {error && <Notice kind="error">{error}</Notice>}
        <button className="btn primary" disabled={disciplines.length === 0}>Salvar</button>
      </form>
    </Modal>
  );
}

export default function Entries() {
  const { can } = useAuth();
  const projects = useLoad(() => api.summaries(new Date().toISOString().slice(0, 10)), []);
  const [projectId, setProjectId] = useState<number | undefined>();
  const [person, setPerson] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [offset, setOffset] = useState(0);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const entries = useLoad(
    () => api.entries({ project_id: projectId, person: person || undefined, date_from: from || undefined, date_to: to || undefined, limit: PAGE, offset }),
    [projectId, person, from, to, offset]);

  const filter = <T,>(set: (v: T) => void) => (v: T) => { set(v); setOffset(0); };
  const page = entries.data;
  const remove = async (id: number) => {
    if (!window.confirm("Excluir este apontamento?")) return;
    try { await api.deleteEntry(id); entries.reload(); } catch (e) { setError(errMsg(e)); }
  };

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Apontamentos</h2>
        {can("manager") && <button className="btn primary" onClick={() => setAdding(true)} disabled={!projects.data?.length}><FontAwesomeIcon icon={faPlus} /> Novo apontamento</button>}
      </div>
      <div className="filters">
        <select aria-label="Projeto" value={projectId ?? ""} onChange={(e) => filter(setProjectId)(e.target.value ? Number(e.target.value) : undefined)}>
          <option value="">Todos os projetos</option>
          {projects.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <input aria-label="Pessoa" placeholder="Buscar pessoa" value={person} onChange={(e) => filter(setPerson)(e.target.value)} />
        <input aria-label="De" type="date" value={from} onChange={(e) => filter(setFrom)(e.target.value)} />
        <input aria-label="Até" type="date" value={to} onChange={(e) => filter(setTo)(e.target.value)} />
      </div>
      {(entries.error || error) && <Notice kind="error">{entries.error ?? error}</Notice>}
      {entries.loading && !page ? <Spinner /> : page && page.items.length === 0 ? <Empty icon={faTableList}>Nenhum apontamento encontrado.</Empty> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Data</th><th>Projeto</th><th>Disciplina</th><th>Pessoa</th><th className="num">Horas</th><th /></tr></thead>
            <tbody>
              {page?.items.map((e) => (
                <tr key={e.id}>
                  <td>{fmtDate(e.date)}</td><td>{e.project}</td><td>{e.discipline}</td><td>{e.person}</td><td className="num">{e.hours}</td>
                  <td className="actions">{can("manager") && <button className="icon-btn danger" aria-label="Excluir apontamento" onClick={() => remove(e.id)}><FontAwesomeIcon icon={faTrash} /></button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {page && page.total > 0 && (
        <div className="pager">
          <span className="muted">{offset + 1} a {Math.min(offset + PAGE, page.total)} de {page.total}</span>
          <button className="btn" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))} aria-label="Página anterior"><FontAwesomeIcon icon={faChevronLeft} /></button>
          <button className="btn" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)} aria-label="Próxima página"><FontAwesomeIcon icon={faChevronRight} /></button>
        </div>
      )}
      {adding && projects.data && <EntryForm projects={projects.data} onClose={() => setAdding(false)} onSaved={entries.reload} />}
    </section>
  );
}
