import { useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faChevronLeft, faChevronRight, faClockRotateLeft } from "@fortawesome/free-solid-svg-icons";
import { api } from "../api";
import { Empty, Notice, Spinner, useLoad } from "../components/ui";

const PAGE = 25;
const ENTITIES = ["", "project", "budget", "time_entry", "person", "user", "budgets", "time_entries"];

export default function Audit() {
  const [entity, setEntity] = useState("");
  const [offset, setOffset] = useState(0);
  const { data, error, loading } = useLoad(() => api.audit({ entity: entity || undefined, limit: PAGE, offset }), [entity, offset]);

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Auditoria</h2>
        <select aria-label="Filtrar por entidade" value={entity} onChange={(e) => { setEntity(e.target.value); setOffset(0); }}>
          {ENTITIES.map((e) => <option key={e} value={e}>{e || "Todas as entidades"}</option>)}
        </select>
      </div>
      {error && <Notice kind="error">{error}</Notice>}
      {loading && !data ? <Spinner /> : data?.items.length === 0 ? <Empty icon={faClockRotateLeft}>Nenhum registro.</Empty> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Quando</th><th>Usuário</th><th>Ação</th><th>Entidade</th><th>Detalhes</th></tr></thead>
            <tbody>
              {data?.items.map((a) => (
                <tr key={a.id}>
                  <td>{new Date(a.at).toLocaleString("pt-BR")}</td><td>{a.user}</td><td>{a.action}</td>
                  <td>{a.entity}{a.entity_id ? ` #${a.entity_id}` : ""}</td><td className="detail-cell">{a.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && data.total > 0 && (
        <div className="pager">
          <span className="muted">{offset + 1} a {Math.min(offset + PAGE, data.total)} de {data.total}</span>
          <button className="btn" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))} aria-label="Página anterior"><FontAwesomeIcon icon={faChevronLeft} /></button>
          <button className="btn" disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)} aria-label="Próxima página"><FontAwesomeIcon icon={faChevronRight} /></button>
        </div>
      )}
    </section>
  );
}
