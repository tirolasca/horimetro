import { useRef, useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faCloudArrowUp, faFileCsv } from "@fortawesome/free-solid-svg-icons";
import { api, type ImportResult } from "../api";
import { Notice, errMsg } from "../components/ui";

function Drop({ label, hint, onFile }: { label: string; hint: string; onFile: (f: File) => void }) {
  const [hover, setHover] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <div className={`drop ${hover ? "hover" : ""}`} role="button" tabIndex={0}
      onClick={() => input.current?.click()} onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setHover(true); }} onDragLeave={() => setHover(false)}
      onDrop={(e) => { e.preventDefault(); setHover(false); const f = e.dataTransfer.files[0]; if (f) onFile(f); }}>
      <FontAwesomeIcon icon={hover ? faCloudArrowUp : faFileCsv} size="2x" />
      <strong>{label}</strong><span>{hint}</span>
      <input ref={input} type="file" accept=".csv" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
    </div>
  );
}

export default function Import() {
  const [results, setResults] = useState<{ name: string; res?: ImportResult; err?: string }[]>([]);
  const send = async (kind: "budgets" | "time-entries", file: File) => {
    try {
      const res = await api.upload(kind, file);
      setResults((r) => [{ name: file.name, res }, ...r].slice(0, 5));
    } catch (e) { setResults((r) => [{ name: file.name, err: errMsg(e) }, ...r].slice(0, 5)); }
  };
  return (
    <section className="panel">
      <h2>Importar dados</h2>
      <p className="muted">Importe primeiro o orçamento e depois os apontamentos. Reimportar o mesmo arquivo não duplica dados.</p>
      <div className="drops">
        <Drop label="Orçamento" hint="projeto, inicio, fim, disciplina, horas_orcadas" onFile={(f) => send("budgets", f)} />
        <Drop label="Apontamentos" hint="projeto, disciplina, pessoa, data, horas" onFile={(f) => send("time-entries", f)} />
      </div>
      {results.map((r, i) => (
        <Notice key={i} kind={r.err || r.res?.errors.length ? "error" : "success"}>
          <b>{r.name}</b>: {r.err ?? `${r.res!.imported} linhas importadas`}
          {r.res?.errors.slice(0, 3).map((e) => <div key={e}><small>{e}</small></div>)}
          {r.res && r.res.errors.length > 3 && <small>e mais {r.res.errors.length - 3} erros</small>}
        </Notice>
      ))}
    </section>
  );
}
