import { useState, type FormEvent } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faArrowRightToBracket, faGaugeHigh, faSpinner } from "@fortawesome/free-solid-svg-icons";
import { useAuth } from "../auth";
import { Field, Notice, errMsg } from "../components/ui";

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try { await login(email, password); } catch (err) { setError(errMsg(err)); } finally { setBusy(false); }
  };

  return (
    <main className="login">
      <form className="panel login-card" onSubmit={submit}>
        <div className="brand"><FontAwesomeIcon icon={faGaugeHigh} /> <span>Horímetro</span></div>
        <p className="muted">Acompanhe o consumo de horas dos seus projetos de engenharia.</p>
        <Field label="E-mail"><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" required autoFocus /></Field>
        <Field label="Senha"><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></Field>
        {error && <Notice kind="error">{error}</Notice>}
        <button className="btn primary" disabled={busy}>
          <FontAwesomeIcon icon={busy ? faSpinner : faArrowRightToBracket} spin={busy} /> Entrar
        </button>
      </form>
    </main>
  );
}
