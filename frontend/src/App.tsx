import { useEffect, useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faCalendarDay, faChartLine, faClockRotateLeft, faDiagramProject, faFileImport, faGaugeHigh,
  faRightFromBracket, faTableList, faUserShield, faUsers,
} from "@fortawesome/free-solid-svg-icons";
import type { IconDefinition } from "@fortawesome/fontawesome-svg-core";
import type { Role } from "./api";
import { AuthProvider, useAuth } from "./auth";
import { Spinner } from "./components/ui";
import { todayISO } from "./format";
import Audit from "./pages/Audit";
import Dashboard from "./pages/Dashboard";
import Entries from "./pages/Entries";
import Import from "./pages/Import";
import Login from "./pages/Login";
import People from "./pages/People";
import Projects from "./pages/Projects";
import Users from "./pages/Users";

const NAV: { id: string; label: string; icon: IconDefinition; min: Role }[] = [
  { id: "painel", label: "Painel", icon: faChartLine, min: "viewer" },
  { id: "projetos", label: "Projetos", icon: faDiagramProject, min: "viewer" },
  { id: "apontamentos", label: "Apontamentos", icon: faTableList, min: "viewer" },
  { id: "pessoas", label: "Pessoas", icon: faUsers, min: "viewer" },
  { id: "importar", label: "Importar", icon: faFileImport, min: "manager" },
  { id: "auditoria", label: "Auditoria", icon: faClockRotateLeft, min: "admin" },
  { id: "usuarios", label: "Usuários", icon: faUserShield, min: "admin" },
];

const ROLE_LABEL: Record<Role, string> = { admin: "Administrador", manager: "Gestor", viewer: "Leitor" };
const pageFromHash = () => location.hash.replace(/^#\/?/, "") || "painel";

function Shell() {
  const { user, logout, can } = useAuth();
  const [page, setPage] = useState(pageFromHash());
  const [asOf, setAsOf] = useState(todayISO());

  useEffect(() => {
    const onHash = () => setPage(pageFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const go = (id: string) => { location.hash = `/${id}`; };
  const items = NAV.filter((n) => can(n.min));
  const active = items.find((n) => n.id === page) ?? items[0];

  return (
    <div className="app">
      <header className="top">
        <div className="brand"><FontAwesomeIcon icon={faGaugeHigh} /> <span>Horímetro</span></div>
        {active.id === "painel" && (
          <label className="date">
            <FontAwesomeIcon icon={faCalendarDay} />
            <input type="date" value={asOf} onChange={(e) => e.target.value && setAsOf(e.target.value)} aria-label="Data de referência" />
          </label>
        )}
        <div className="who">
          <span>{user!.name}<small>{user!.organization} · {ROLE_LABEL[user!.role]}</small></span>
          <button className="btn" onClick={logout}><FontAwesomeIcon icon={faRightFromBracket} /> Sair</button>
        </div>
      </header>
      <nav className="tabs" aria-label="Seções">
        {items.map((n) => (
          <a key={n.id} href={`#/${n.id}`} className={n.id === active.id ? "on" : ""} aria-current={n.id === active.id ? "page" : undefined}>
            <FontAwesomeIcon icon={n.icon} /> {n.label}
          </a>
        ))}
      </nav>
      <main key={active.id} className="page">
        {active.id === "painel" && <Dashboard asOf={asOf} onNavigate={go} />}
        {active.id === "projetos" && <Projects />}
        {active.id === "apontamentos" && <Entries />}
        {active.id === "pessoas" && <People />}
        {active.id === "importar" && <Import />}
        {active.id === "auditoria" && <Audit />}
        {active.id === "usuarios" && <Users currentId={user!.id} />}
      </main>
    </div>
  );
}

function Gate() {
  const { user, ready } = useAuth();
  if (!ready) return <div className="app"><Spinner /></div>;
  return user ? <Shell /> : <Login />;
}

export default function App() {
  return <AuthProvider><Gate /></AuthProvider>;
}
