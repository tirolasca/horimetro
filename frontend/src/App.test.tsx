import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { Role } from "./api";

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

function mockApi(role: Role) {
  const user = { id: 1, name: "Ana", email: "ana@x.com", role, organization: "Empresa A" };
  vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.includes("/auth/login")) {
      const { password } = JSON.parse(String(init?.body));
      return password === "senha-correta-1" ? json({ access_token: "tok", user }) : json({ detail: "E-mail ou senha incorretos" }, 401);
    }
    if (url.includes("/auth/me")) return json(user);
    if (url.includes("/overallocation")) return json([]);
    if (url.includes("/alerts"))
      return json([{ project_id: 1, project: "Obra A", discipline: "Civil", status: "critical", consumed_pct: 120, reason: "120% das horas consumidas" }]);
    if (url.includes("/burn"))
      return json([{ project_id: 1, project: "Obra A", discipline: "Civil", budget_hours: 100, spent_hours: 120, consumed_pct: 120, weekly_rate: 10, depletion_date: null, project_end: "2026-12-31", overrun_risk: true, status: "critical" }]);
    if (url.includes("/projects"))
      return json([{ id: 1, name: "Obra A", budget_hours: 100, spent_hours: 120, consumed_pct: 120, status: "critical", start_date: "2026-01-01", end_date: "2026-12-31" }]);
    return json({}, 404);
  }));
}

async function signIn(password = "senha-correta-1") {
  const user = userEvent.setup();
  render(<App />);
  await user.type(await screen.findByLabelText("E-mail"), "ana@x.com");
  await user.type(screen.getByLabelText("Senha"), password);
  await user.click(screen.getByRole("button", { name: /entrar/i }));
}

describe("App", () => {
  beforeEach(() => mockApi("viewer"));

  it("pede login e mostra a mensagem da API quando a senha está errada", async () => {
    await signIn("senha-errada-1");
    expect(await screen.findByRole("alert")).toHaveTextContent("E-mail ou senha incorretos");
  });

  it("entra e mostra o painel com alertas", async () => {
    await signIn();
    expect(await screen.findByText("Consumo por disciplina")).toBeInTheDocument();
    expect(await screen.findByText("120% das horas consumidas")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /120 horas/ })).toBeInTheDocument();
  });

  it("leitor não vê Importar, Auditoria nem Usuários", async () => {
    await signIn();
    await screen.findByText("Consumo por disciplina");
    const nav = screen.getByRole("navigation", { name: "Seções" });
    expect(nav).toHaveTextContent("Apontamentos");
    expect(nav).not.toHaveTextContent("Importar");
    expect(nav).not.toHaveTextContent("Auditoria");
    expect(nav).not.toHaveTextContent("Usuários");
  });

  it("administrador vê todas as seções e sair volta ao login", async () => {
    mockApi("admin");
    await signIn();
    const nav = await screen.findByRole("navigation", { name: "Seções" });
    await waitFor(() => expect(nav).toHaveTextContent("Auditoria"));
    expect(nav).toHaveTextContent("Usuários");
    await userEvent.click(screen.getByRole("button", { name: /sair/i }));
    expect(await screen.findByLabelText("E-mail")).toBeInTheDocument();
  });
});
