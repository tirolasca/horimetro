import { useState, type FormEvent } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faPlus } from "@fortawesome/free-solid-svg-icons";
import { api, type AppUser, type Role } from "../api";
import { Field, Modal, Notice, Spinner, errMsg, useLoad } from "../components/ui";

const ROLES: Record<Role, string> = { admin: "Administrador", manager: "Gestor", viewer: "Leitor" };

function NewUser({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ name: "", email: "", password: "", role: "viewer" as Role });
  const [error, setError] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try { await api.createUser(f); onSaved(); onClose(); } catch (err) { setError(errMsg(err)); }
  };
  return (
    <Modal title="Novo usuário" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Nome"><input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} required /></Field>
        <Field label="E-mail"><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required /></Field>
        <Field label="Senha inicial (mínimo 10 caracteres)"><input type="password" minLength={10} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} autoComplete="new-password" required /></Field>
        <Field label="Papel">
          <select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value as Role })}>
            {Object.entries(ROLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </Field>
        {error && <Notice kind="error">{error}</Notice>}
        <button className="btn primary">Criar usuário</button>
      </form>
    </Modal>
  );
}

export default function Users({ currentId }: { currentId: number }) {
  const { data, error, loading, reload } = useLoad(() => api.users(), []);
  const [adding, setAdding] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const patch = async (u: AppUser, body: Parameters<typeof api.updateUser>[1]) => {
    try { await api.updateUser(u.id, body); setActionError(null); reload(); } catch (e) { setActionError(errMsg(e)); reload(); }
  };

  if (loading && !data) return <Spinner />;
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Usuários</h2>
        <button className="btn primary" onClick={() => setAdding(true)}><FontAwesomeIcon icon={faPlus} /> Novo usuário</button>
      </div>
      <p className="muted">Gestores importam e editam dados; leitores apenas consultam; administradores também gerenciam usuários, excluem projetos e veem a auditoria.</p>
      {(error || actionError) && <Notice kind="error">{error ?? actionError}</Notice>}
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Nome</th><th>E-mail</th><th>Papel</th><th>Situação</th></tr></thead>
          <tbody>
            {data?.map((u) => (
              <tr key={u.id} className={u.is_active ? "" : "muted-row"}>
                <td>{u.name}</td><td>{u.email}</td>
                <td>
                  <select aria-label={`Papel de ${u.name}`} value={u.role} disabled={u.id === currentId} onChange={(e) => patch(u, { role: e.target.value as Role })}>
                    {Object.entries(ROLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </td>
                <td>
                  <button className="btn" disabled={u.id === currentId} onClick={() => patch(u, { is_active: !u.is_active })}>{u.is_active ? "Desativar" : "Reativar"}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {adding && <NewUser onClose={() => setAdding(false)} onSaved={reload} />}
    </section>
  );
}
