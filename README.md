<div align="center">

# Horímetro

**Controle de consumo de horas em projetos de engenharia: do orçamento por disciplina à previsão de estouro.**

[![CI](https://github.com/tirolasca/horimetro/actions/workflows/ci.yml/badge.svg)](https://github.com/tirolasca/horimetro/actions/workflows/ci.yml)
[![CodeQL](https://github.com/tirolasca/horimetro/actions/workflows/codeql.yml/badge.svg)](https://github.com/tirolasca/horimetro/actions/workflows/codeql.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

[Contexto](#contexto-do-projeto) · [Funcionalidades](#funcionalidades) · [Arquitetura](#arquitetura) · [Instalação](#instalação-e-execução) · [Deploy](#deploy) · [API](#api) · [Segurança](#segurança) · [Roadmap](#roadmap)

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
- pessoas acima da capacidade semanal passam despercebidas;
- não há registro de quem alterou o quê.

## Funcionalidades

Tudo o que está nesta tabela **está implementado e coberto por testes automatizados**.

| Área | O que faz |
|---|---|
| **Consumo e previsão** | Horas orçadas × realizadas por disciplina; projeta a data em que as horas acabam com o ritmo médio das últimas 4 semanas |
| **Alertas** | **Atenção** (≥ 80% ou projeção de esgotar antes do fim do projeto) e **Crítico** (≥ 100%) |
| **Superalocação** | Pessoas acima da capacidade semanal (configurável por pessoa) em cada semana ISO |
| **Gestão de dados** | Cadastro e edição de projetos, orçamento por disciplina, apontamentos (lançamento individual, filtros e paginação) e capacidade das pessoas |
| **Importação de CSV** | Orçamento e apontamentos; `,` ou `;`, datas ISO ou `dd/mm/aaaa`, decimal com vírgula; erros linha a linha; idempotente |
| **Exportação** | Consumo por projeto e superalocação em CSV (compatível com Excel, com proteção contra injeção de fórmulas) |
| **Autenticação e papéis** | Login com JWT, três papéis (veja abaixo), troca de senha, bloqueio por tentativas excessivas |
| **Multiempresa** | Cada organização enxerga somente os próprios dados; isolamento verificado por testes |
| **Auditoria** | Registro imutável de quem criou, alterou, excluiu ou importou o quê (visível ao administrador) |
| **Operação** | Migrations (Alembic), PostgreSQL ou SQLite, logs JSON com `X-Request-ID`, healthcheck do banco, imagens Docker sem root |

### Papéis

| Papel | Pode |
|---|---|
| **Leitor** | Consultar painel, projetos, apontamentos, pessoas e exportar relatórios |
| **Gestor** | Tudo do leitor + criar/editar projetos e orçamentos, lançar/excluir apontamentos, importar CSV, ajustar capacidades |
| **Administrador** | Tudo do gestor + excluir projetos, gerenciar usuários e ver a auditoria |

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] -->|HTTPS| C[Caddy<br/>TLS automático]
    C --> N[nginx<br/>frontend React]
    N -->|/api| A[FastAPI]
    A --> P[(PostgreSQL)]
    subgraph API
      R[routers + deps<br/>autenticação e papéis] --> V[services<br/>burn · analytics · importer · audit]
      V --> M[SQLAlchemy models]
    end
    A --- R
```

```mermaid
erDiagram
    ORGANIZATION ||--o{ APP_USER : possui
    ORGANIZATION ||--o{ PROJECT : possui
    ORGANIZATION ||--o{ PERSON : possui
    ORGANIZATION ||--o{ AUDIT_LOG : registra
    PROJECT ||--o{ DISCIPLINE_BUDGET : orça
    PROJECT ||--o{ TIME_ENTRY : recebe
    PERSON ||--o{ TIME_ENTRY : lança
```

- **`services/burn.py`** concentra as regras de negócio (consumo, previsão, status, superalocação) sem depender de banco.
- **Todo acesso a dados é filtrado pela organização do usuário autenticado**; recursos de outra organização respondem 404.
- **O papel é lido do banco a cada requisição**, então desativar um usuário revoga o acesso imediatamente.

### Stack

| Camada | Tecnologias |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.1, Alembic, PyJWT, psycopg 3, Uvicorn |
| Banco | PostgreSQL 17 (produção) · SQLite (desenvolvimento e testes) |
| Frontend | React 19, TypeScript 6, Vite 8, Font Awesome 7 |
| Qualidade | pytest (SQLite e PostgreSQL), Vitest + Testing Library, ESLint, `tsc`, pip-audit, npm audit, CodeQL |
| Entrega | Docker Compose, nginx, Caddy, GitHub Actions (CI e imagens no GHCR), Dependabot |

### Estrutura

```
horimetro/
├── backend/        API (app/routers, app/services, app/models.py, migrations/, tests/)
├── frontend/       Interface React (src/pages, src/components, testes)
├── deploy/         Caddyfile
├── docs/           DEPLOY.md e roteiro de branches
├── sample-data/    CSVs fictícios
├── scripts/        load-sample.sh, backup-db.sh
├── .github/        CI, release, CodeQL, Dependabot
├── docker-compose.yml        desenvolvimento
├── docker-compose.prod.yml   produção (PostgreSQL + Caddy)
└── render.yaml               blueprint do Render (não validado)
```

## Instalação e execução

### Com Docker (desenvolvimento)

```bash
docker compose up --build
./scripts/load-sample.sh      # carrega os dados de exemplo
```

Abra http://localhost:8080 e entre com `admin@horimetro.local` / `horimetro-dev-123` (**credencial apenas de desenvolvimento**, definida no `docker-compose.yml`). Documentação da API em http://localhost:8000/docs.

### Sem Docker

Pré-requisitos: Python 3.12+ e Node.js 22+.

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
BOOTSTRAP_ADMIN_EMAIL=admin@horimetro.local BOOTSTRAP_ADMIN_PASSWORD=horimetro-dev-123 uvicorn app.main:app --reload

# frontend (outro terminal)
cd frontend
npm ci
npm run dev                   # http://localhost:5173
```

### Variáveis de ambiente (backend)

| Variável | Padrão | Descrição |
|---|---|---|
| `ENV` | `development` | Use `production` em produção (exige `SECRET_KEY` forte) |
| `DATABASE_URL` | `sqlite:///./horimetro.db` | SQLAlchemy; aceita `postgresql://` e `postgres://` |
| `SECRET_KEY` | aleatória em desenvolvimento | Assinatura dos tokens; **obrigatória (≥ 32 caracteres) em produção** |
| `ACCESS_TOKEN_MINUTES` | `480` | Validade do token |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:8080` | Origens permitidas, separadas por vírgula |
| `BOOTSTRAP_ORG_NAME` / `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD` | vazio | Cria a primeira organização e o administrador, só se não houver usuários |
| `LOGIN_MAX_ATTEMPTS` / `LOGIN_WINDOW_SECONDS` | `5` / `900` | Limite de falhas de login por IP e e-mail |
| `MAX_UPLOAD_MB` / `MAX_HOURS_PER_ENTRY` | `5` / `24` | Limites de importação e por lançamento |
| `LOG_LEVEL` | `INFO` | Nível de log |

Frontend: `VITE_API_URL` (opcional, URL da API quando não há proxy em `/api`).

### Novas organizações e usuários

```bash
python -m app.cli create-org --name "Outra Empresa" --admin-email admin@outra.com
python -m app.cli create-user --org "Outra Empresa" --email gestor@outra.com --name "Gestor" --role manager
```

Não há cadastro público: organizações são criadas por quem opera o sistema.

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

## Deploy

O guia completo está em [docs/DEPLOY.md](docs/DEPLOY.md). Resumo para um servidor com Docker:

```bash
cp .env.example .env            # preencha DOMAIN, SECRET_KEY, POSTGRES_PASSWORD e o administrador inicial
docker compose -f docker-compose.prod.yml up -d --build
```

Sobem PostgreSQL, API (aplica as migrations ao iniciar), frontend e Caddy com HTTPS automático. Há também um blueprint para o Render (`render.yaml`, não validado) e imagens publicadas no GHCR a cada tag `v*.*.*`.

## API

Todas as rotas, exceto `/health` e `/auth/login`, exigem `Authorization: Bearer <token>`. Documentação interativa em `/docs`.

| Grupo | Rotas | Papel mínimo |
|---|---|---|
| Auth | `POST /auth/login`, `GET /auth/me`, `POST /auth/password` | — / qualquer |
| Painel | `GET /projects?as_of=`, `GET /projects/{id}/burn`, `GET /alerts`, `GET /overallocation` | leitor |
| Exportação | `GET /projects/{id}/burn.csv`, `GET /overallocation.csv` | leitor |
| Projetos | `GET /projects/{id}`, `POST /projects`, `PATCH /projects/{id}`, `PUT`/`DELETE /projects/{id}/budgets/{disciplina}` | leitor / gestor |
| Projetos | `DELETE /projects/{id}` | administrador |
| Apontamentos | `GET /time-entries` (filtros e paginação), `POST /time-entries`, `DELETE /time-entries/{id}` | leitor / gestor |
| Pessoas | `GET /people`, `PATCH /people/{id}` | leitor / gestor |
| Importação | `POST /import/budgets`, `POST /import/time-entries` | gestor |
| Usuários | `GET`/`POST /users`, `PATCH /users/{id}` | administrador |
| Auditoria | `GET /audit` | administrador |
| Operação | `GET /health` | público |

## Testes e qualidade

```bash
cd backend  && pip install -r requirements-dev.txt && pytest
cd frontend && npm run typecheck && npm run lint && npm test && npm run build
```

O backend também roda contra PostgreSQL com `TEST_DATABASE_URL=postgresql://... pytest`. O workflow [CI](.github/workflows/ci.yml) executa tudo isso a cada push e pull request (inclusive migrations e testes em PostgreSQL, `pip-audit`, `npm audit` e um teste de ponta a ponta da stack Docker). O [CodeQL](.github/workflows/codeql.yml) faz análise estática e o Dependabot propõe atualizações semanais.

## Segurança

Implementado e testado:

- senhas com scrypt (biblioteca padrão), mínimo de 10 caracteres, mensagens de login que não revelam se o e-mail existe e bloqueio por tentativas excessivas;
- tokens JWT assinados, com expiração; usuário e papel revalidados no banco a cada requisição;
- isolamento entre organizações e controle de acesso por papel em todas as rotas;
- validação de entradas (Pydantic), limites de upload e de horas, proteção contra injeção de fórmulas nos CSVs exportados, CORS restrito;
- trilha de auditoria, logs sem corpo de requisição, containers sem root e cabeçalhos de segurança no nginx;
- dependências sem vulnerabilidades conhecidas na data da última auditoria; em produção a aplicação **recusa iniciar** sem `SECRET_KEY` forte.

Limitações conhecidas (não implementadas):

- sem recuperação de senha por e-mail, autenticação em dois fatores, renovação de token ou revogação de sessões; o token fica no `sessionStorage` do navegador;
- o bloqueio de tentativas de login é por processo (com várias réplicas da API, use um limitador compartilhado);
- horas são armazenadas como ponto flutuante;
- nenhuma certificação ou revisão de segurança externa foi realizada.

## Solução de problemas

| Sintoma | Causa provável |
|---|---|
| "Não foi possível conectar à API" | API fora do ar ou `VITE_API_URL`/proxy incorretos |
| 401 logo após entrar | Relógio do servidor desajustado ou `SECRET_KEY` diferente entre réplicas |
| API não inicia em produção | `SECRET_KEY` ausente ou com menos de 32 caracteres |
| Erro de CORS | Inclua a origem em `CORS_ORIGINS` |
| Importação de apontamentos rejeitada | Orçamento ainda não importado ou disciplina não orçada no projeto |
| 429 no login | Muitas tentativas; aguarde a janela de bloqueio (15 min por padrão) |

## Roadmap

Nada abaixo está implementado.

1. Recuperação de senha por e-mail e autenticação em dois fatores.
2. Horas como valor decimal exato ou minutos inteiros.
3. Limitador de tentativas compartilhado (Redis) e revogação de sessões.
4. Histórico de burn semana a semana com gráfico de evolução; relatórios em PDF.
5. Feriados e calendário por pessoa na capacidade semanal.
6. Notificações por e-mail ou Slack quando uma disciplina entrar em atenção.
7. Integração com ERP ou sistema de apontamento no lugar do CSV.
8. Avaliar a extensão para **horímetro de equipamentos** (horas de operação de ativos) e manutenção preventiva.

## Contribuição e licença

Contribuições seguem o fluxo descrito em [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md): uma branch por issue, um pull request por branch e commits no padrão [Conventional Commits](https://www.conventionalcommits.org/).

Este repositório ainda **não possui arquivo de licença**; até que um seja adicionado, todos os direitos permanecem reservados ao autor.
