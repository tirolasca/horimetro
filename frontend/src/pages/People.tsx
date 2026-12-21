import { useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faCheck, faUsers } from "@fortawesome/free-solid-svg-icons";
import { api, type Person } from "../api";
import { useAuth } from "../auth";
import { Empty, Notice, Spinner, errMsg, useLoad } from "../components/ui";

function Row({ person, onSaved }: { person: Person; onSaved: () => void }) {
  const { can } = useAuth();
  const [value, setValue] = useState(String(person.weekly_capacity));
  const [error, setError] = useState<string | null>(null);
  const dirty = Number(value.replace(",", ".")) !== person.weekly_capacity;

  const save = async () => {
    try { await api.updatePerson(person.id, Number(value.replace(",", "."))); setError(null); onSaved(); } catch (e) { setError(errMsg(e)); }
  };
  return (
    <tr>
      <td>{person.name}</td>
      <td className="num">
        {can("manager") ? (
          <span className="inline-edit">
            <input aria-label={`Capacidade semanal de ${person.name}`} inputMode="decimal" value={value} onChange={(e) => setValue(e.target.value)} />
            <button className="icon-btn" disabled={!dirty} onClick={save} aria-label="Salvar capacidade"><FontAwesomeIcon icon={faCheck} /></button>
          </span>
        ) : person.weekly_capacity}
        {error && <small className="risk"> {error}</small>}
      </td>
    </tr>
  );
}

export default function People() {
  const { data, error, loading, reload } = useLoad(() => api.people(), []);
  if (loading && !data) return <Spinner />;
  return (
    <section className="panel">
      <h2>Pessoas</h2>
      <p className="muted">Capacidade semanal (em horas) usada para detectar superalocação. Pessoas são criadas automaticamente ao importar ou registrar apontamentos.</p>
      {error && <Notice kind="error">{error}</Notice>}
      {data?.length === 0 && <Empty icon={faUsers}>Nenhuma pessoa cadastrada ainda.</Empty>}
      {!!data?.length && (
        <table className="table"><thead><tr><th>Nome</th><th className="num">Capacidade semanal (h)</th></tr></thead>
          <tbody>{data.map((p) => <Row key={p.id} person={p} onSaved={reload} />)}</tbody></table>
      )}
    </section>
  );
}
