import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faCircleCheck, faFire, faSpinner, faTriangleExclamation, faXmark } from "@fortawesome/free-solid-svg-icons";
import type { IconDefinition } from "@fortawesome/fontawesome-svg-core";
import type { Status } from "../api";
import { nf, odometerDigits } from "../format";

export const STATUS: Record<Status, { label: string; icon: IconDefinition }> = {
  ok: { label: "No prazo", icon: faCircleCheck },
  attention: { label: "Atenção", icon: faTriangleExclamation },
  critical: { label: "Crítico", icon: faFire },
};

export function Badge({ status }: { status: Status }) {
  return <span className={`badge ${status}`}><FontAwesomeIcon icon={STATUS[status].icon} /> {STATUS[status].label}</span>;
}

/** Horímetro: dígitos que rolam até o valor. */
export function Odometer({ value }: { value: number }) {
  return (
    <div className="odometer" role="img" aria-label={`${nf.format(value)} horas`}>
      {odometerDigits(value).map((d, i) => (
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

export function Bar({ pct, status }: { pct: number; status: Status }) {
  const [w, setW] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setW(Math.min(pct, 100)));
    return () => cancelAnimationFrame(id);
  }, [pct]);
  return (
    <div className="bar" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}>
      <div className={`fill ${status}`} style={{ width: `${w}%` }} />
      {pct > 100 && <span className="over">+{Math.round(pct - 100)}%</span>}
    </div>
  );
}

export function Spinner({ label = "Carregando" }: { label?: string }) {
  return <p className="empty" role="status"><FontAwesomeIcon icon={faSpinner} spin /> {label}...</p>;
}

export function Empty({ icon, children }: { icon: IconDefinition; children: ReactNode }) {
  return <p className="empty"><FontAwesomeIcon icon={icon} /> {children}</p>;
}

export function Notice({ kind, children }: { kind: "error" | "success"; children: ReactNode }) {
  return (
    <div className={`notice ${kind}`} role={kind === "error" ? "alert" : "status"}>
      <FontAwesomeIcon icon={kind === "error" ? faTriangleExclamation : faCircleCheck} />
      <div>{children}</div>
    </div>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    ref.current?.querySelector<HTMLElement>("input,select,button")?.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} ref={ref}>
        <header><h2>{title}</h2><button className="icon-btn" onClick={onClose} aria-label="Fechar"><FontAwesomeIcon icon={faXmark} /></button></header>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="field"><span>{label}</span>{children}</label>;
}

/** Carrega dados assíncronos com estados de carregamento e erro. `deps` deve conter apenas valores primitivos. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const fnRef = useRef(fn);
  useEffect(() => { fnRef.current = fn; });
  const [tick, setTick] = useState(0);
  const key = `${JSON.stringify(deps)}:${tick}`;
  const [result, setResult] = useState<{ key: string; data: T | null; error: string | null }>({ key: "", data: null, error: null });

  useEffect(() => {
    let cancelled = false;
    fnRef.current().then(
      (data) => { if (!cancelled) setResult({ key, data, error: null }); },
      (e) => { if (!cancelled) setResult((r) => ({ key, data: r.data, error: errMsg(e) })); },
    );
    return () => { cancelled = true; };
  }, [key]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data: result.data, error: result.error, loading: result.key !== key, reload };
}

export function errMsg(e: unknown) { return e instanceof Error ? e.message : "Erro inesperado"; }
