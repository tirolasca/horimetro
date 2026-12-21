<div align="center">

# Horímetro

**Controle de consumo de horas em projetos de engenharia: do orçamento por disciplina à previsão de estouro.**

[![CI](https://github.com/tirolasca/horimetro/actions/workflows/ci.yml/badge.svg)](https://github.com/tirolasca/horimetro/actions/workflows/ci.yml)
[![CodeQL](https://github.com/tirolasca/horimetro/actions/workflows/codeql.yml/badge.svg)](https://github.com/tirolasca/horimetro/actions/workflows/codeql.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

[Contexto](#contexto-do-projeto) · [Funcionalidades](#funcionalidades) · [Arquitetura](#arquitetura) · [Instalação](#instalação-e-execução) · [API](#api) · [Segurança](#segurança) · [Roadmap](#roadmap)

</div>

---

## Contexto do projeto

O Horímetro foi desenvolvido como resposta ao desafio técnico proposto pela **Plus Natural Resources (+NR)**, empresa multidisciplinar de engenharia e gestão de projetos, em seu processo seletivo. O desafio pedia que o candidato escolhesse uma dor real de uma empresa cujo trabalho gira em torno de *horas, pessoas e tecnologia* e construísse uma solução para ela.

A dor escolhida foi a falta de visibilidade sobre o **consumo do orçamento de horas** durante a execução dos projetos. Este repositório é a implementação dessa solução e vem sendo evoluído com padrões de software profissional (testes, CI, análise de segurança e containers).

> A +NR não é cliente nem usuária do sistema, e o projeto não tem vínculo comercial com a empresa. O nome da empresa é citado apenas para identificar a origem do desafio.

## O problema

Em empresas de engenharia, o orçamento de um projeto é essencialmente um conjunto de **horas por disciplina** (elétrica, mecânica, civil, planejamento etc.). Na prática:

- o estouro só aparece no fechamento do mês, quando já não há o que fazer;
- apontamentos ficam em planilhas, e o cruzamento entre orçado e realizado é manual;
- pessoas acima da capacidade semanal passam despercebidas.

## Funcionalidades

Tudo o que está nesta tabela **está implementado e coberto por testes automatizados** (backend) ou verificado por build, lint e testes (frontend).

| Funcionalidade | Detalhes |
|---|---|
| Importação de CSV | Orçamento e apontamentos; aceita `,` ou `;`, datas ISO ou `dd/mm/aaaa`, decimal com vírgula; erros reportados linha a linha; reimportar não duplica |
| Consumo por disciplina | Horas orçadas × realizadas e percentual consumido |
| Previsão de estouro | Ritmo médio das últimas 4 semanas projetado até esgotar as horas, comparado ao fim do projeto |
| Alertas | **Atenção** (≥ 80% ou projeção de esgotar antes do prazo) e **Crítico** (≥ 100%) |
| Superalocação | Pessoas acima da capacidade semanal (padrão 40 h) por semana ISO |
| Dashboard | Horímetro animado, barras de consumo, alertas, superalocação e upload por arrastar e soltar |
| Operação | Logs estruturados em JSON, `X-Request-ID`, healthcheck com verificação do banco, limites de upload e de horas por lançamento |

O que **não** existe ainda (autenticação, usuários, multiempresa, migrations, cadastro de equipamentos) está no [Roadmap](#roadmap).

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] -->|HTTP :8080| N[nginx<br/>frontend React]
    N -->|/api| A[FastAPI<br/>backend]
    A --> S[(SQLite)]
    subgraph Backend
      R[routers] --> V[services<br/>burn · analytics · importer]
      V --> M[models SQLAlchemy]
    end
    A --- R
```

- **`services/burn.py`** concentra as regras de negócio (consumo, previsão, status, superalocação) sem depender de banco, o que as torna fáceis de testar.
- **`services/importer.py`** valida e grava os CSVs de forma idempotente.
- **`services/analytics.py`** monta as consultas que alimentam os endpoints.

### Stack

| Camada | Tecnologias |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.1, SQLite, Uvicorn |
| Frontend | React 19, TypeScript 6, Vite 8, Font Awesome 7 |
| Qualidade | pytest, Vitest, ESLint, `tsc`, pip-audit, npm audit, CodeQL |
| Entrega | Docker Compose, nginx, GitHub Actions, Dependabot |

### Estrutura

```
horimetro/
├── backend/        API (app/routers, app/services, app/models.py, tests/)
├── frontend/       Interface React (src/, testes e lint)
├── sample-data/    CSVs fictícios de exemplo
├── scripts/        load-sample.sh
├── docs/           Roteiro de branches e commits
├── .github/        CI, CodeQL, Dependabot, template de PR
└── docker-compose.yml
```

## Instalação e execução

### Com Docker

```bash
docker compose up --build
./scripts/load-sample.sh        # carrega os dados de exemplo
```

Interface em http://localhost:8080 · API e documentação interativa em http://localhost:8000/docs.

### Sem Docker

Pré-requisitos: Python 3.12+ e Node.js 22+.

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend (outro terminal)
cd frontend
npm ci
npm run dev                     # http://localhost:5173
```

### Variáveis de ambiente (backend)

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./horimetro.db` | String de conexão SQLAlchemy |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:8080` | Origens permitidas, separadas por vírgula |
| `MAX_UPLOAD_MB` | `5` | Tamanho máximo de CSV |
| `MAX_HOURS_PER_ENTRY` | `24` | Máximo de horas por lançamento |
| `LOG_LEVEL` | `INFO` | Nível de log |

### Formato dos CSVs

```csv
# orcamento.csv
projeto,inicio,fim,disciplina,horas_orcadas
Parque Solar Alfa,2026-10-01,2027-03-31,Elétrica,1000
```

```csv
# apontamentos.csv
projeto,disciplina,pessoa,data,horas
Parque Solar Alfa,Elétrica,Diego Alves,2026-12-14,8
```

Importe o orçamento antes dos apontamentos. Disciplinas precisam estar orçadas no projeto.

## API

| Método | Rota | Descrição |
|---|---|---|
| POST | `/import/budgets` | Importa orçamento (CSV) |
| POST | `/import/time-entries` | Importa apontamentos (CSV) |
| GET | `/projects?as_of=` | Resumo de cada projeto |
| GET | `/projects/{id}/burn?as_of=` | Consumo e previsão por disciplina |
| GET | `/alerts?as_of=` | Disciplinas em atenção ou críticas |
| GET | `/overallocation?week=&as_of=` | Pessoas acima da capacidade |
| GET | `/health` | Verifica a API e o banco |

`as_of` (data de referência) assume hoje por padrão. Documentação interativa em `/docs`.

## Testes e qualidade

```bash
cd backend  && pip install -r requirements-dev.txt && pytest
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```

O workflow [CI](.github/workflows/ci.yml) executa esses passos a cada push e pull request, além de `pip-audit`, `npm audit` e o build da stack com Docker Compose. O [CodeQL](.github/workflows/codeql.yml) roda análise estática, e o Dependabot propõe atualizações semanais.

## Segurança

Implementado:

- dependências sem vulnerabilidades conhecidas na data da última auditoria (`pip-audit` e `npm audit`);
- CORS restrito às origens configuradas e apenas aos métodos usados;
- limite de tamanho de upload e de horas por lançamento;
- containers executando sem privilégios de root e cabeçalhos de segurança no nginx;
- logs sem corpo de requisição.

**Limitação importante:** a aplicação **ainda não possui autenticação nem controle de acesso**. Não a exponha à internet nem a utilize com dados reais de clientes antes de implementar o item correspondente do roadmap.

## Solução de problemas

| Sintoma | Causa provável |
|---|---|
| Interface mostra "Falha ao consultar a API" | Backend fora do ar; no modo local ele deve estar em `localhost:8000` |
| Importação de apontamentos retorna erros de "projeto não encontrado" | O orçamento ainda não foi importado |
| Linha rejeitada por "disciplina não orçada" | A disciplina não existe no orçamento do projeto |
| Erro de CORS no navegador | Inclua a origem em `CORS_ORIGINS` |

## Roadmap

Prioridades em ordem de dependência. Nada abaixo está implementado.

1. **Autenticação e autorização** (usuários, papéis, sessões seguras).
2. **Migrations** (Alembic) no lugar da criação automática de tabelas e **PostgreSQL** para produção.
3. **Multiempresa** com isolamento de dados por organização.
4. **Auditoria de alterações** e cadastro/edição de projetos, pessoas e capacidades pela interface.
5. **Exportação** de relatórios (CSV e PDF) e histórico de burn semana a semana.
6. **Paginação e filtros** nas listagens.
7. Avaliar a extensão para **horímetro de equipamentos** (horas de operação de ativos) e manutenção preventiva.

## Contribuição e licença

Contribuições seguem o fluxo descrito em [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md): uma branch por issue, um pull request por branch e commits no padrão [Conventional Commits](https://www.conventionalcommits.org/).

Este repositório ainda **não possui arquivo de licença**; até que um seja adicionado, todos os direitos permanecem reservados ao autor.
