# Horímetro

Painel de consumo de horas para projetos de engenharia: mostra quanto do orçamento de horas de cada disciplina já foi gasto, **prevê quando ele vai acabar** e avisa antes do estouro. Também aponta quem está acima da capacidade semanal.

> Teste técnico da Plus Natural Resources (+NR).

## O problema

Em empresas de engenharia e gestão de projetos, o orçamento é basicamente horas por disciplina (elétrica, mecânica, civil, planejamento etc.). Na prática:

- O estouro de horas só aparece no fechamento do mês, quando já não dá para agir.
- Os apontamentos ficam em planilhas, e ninguém cruza orçado × realizado por disciplina com frequência.
- Algumas pessoas passam da capacidade semanal enquanto outras ficam ociosas, e isso passa despercebido.

## A solução

O Horímetro importa o orçamento e os apontamentos por CSV e calcula, para cada disciplina:

| Recurso | O que faz |
|---|---|
| **Consumo** | Horas orçadas × realizadas e % consumido |
| **Previsão de estouro** | Projeta a data em que as horas acabam, usando o ritmo médio das últimas 4 semanas |
| **Alertas** | Atenção (≥ 80% ou projeção de esgotar antes do fim do projeto) e Crítico (≥ 100%) |
| **Superalocação** | Pessoas com mais horas na semana ISO do que a capacidade (padrão 40 h) |
| **Importação** | Upload de CSV com validação linha a linha; reimportar não duplica dados |

A tela principal tem um horímetro (odômetro) com o total de horas apontadas, barras de consumo animadas, painel de alertas e área de upload.

<!-- Adicione prints em docs/screenshots/ e referencie aqui -->
![Dashboard](docs/screenshots/dashboard.png)

## Stack e decisões

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 e SQLite. Escolhi SQLite para o avaliador subir tudo sem infraestrutura; trocar por Postgres é mudar a `DATABASE_URL`.
- **Frontend:** React 18, TypeScript, Vite e Font Awesome. Animações em CSS puro, respeitando `prefers-reduced-motion`.
- **Regras de negócio isoladas** em `backend/app/services/burn.py`, sem dependência de banco, o que facilita os testes.
- **Docker Compose** para subir tudo com um comando.

### Premissas

- Ritmo = média de horas/semana nas últimas 4 semanas até a data de referência.
- Capacidade semanal padrão de 40 h por pessoa.
- Apontamentos só podem usar disciplinas já orçadas no projeto.
- A data de referência (`as_of`) é a data de hoje por padrão e pode ser alterada na interface.

## Como rodar

### Com Docker

```bash
docker compose up --build
./scripts/load-sample.sh      # carrega os dados de exemplo
```

- Interface: http://localhost:8080
- API e documentação interativa: http://localhost:8000/docs

### Sem Docker

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend (em outro terminal)
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

Depois, carregue os dados de exemplo com `./scripts/load-sample.sh` ou pelo painel **Importar dados** na interface.

## Formato dos CSVs

Aceita `,` ou `;`, datas `AAAA-MM-DD` ou `DD/MM/AAAA` e decimal com ponto ou vírgula.

**Orçamento** (`sample-data/orcamento.csv`)

```csv
projeto,inicio,fim,disciplina,horas_orcadas
Parque Solar Alfa,2026-10-01,2027-03-31,Elétrica,1000
```

**Apontamentos** (`sample-data/apontamentos.csv`)

```csv
projeto,disciplina,pessoa,data,horas
Parque Solar Alfa,Elétrica,Diego Alves,2026-12-14,8
```

Importe o orçamento antes dos apontamentos. Linhas inválidas são ignoradas e listadas na resposta.

## API

| Método | Rota | Descrição |
|---|---|---|
| POST | `/import/budgets` | Importa orçamento (CSV) |
| POST | `/import/time-entries` | Importa apontamentos (CSV) |
| GET | `/projects?as_of=` | Resumo de cada projeto |
| GET | `/projects/{id}/burn?as_of=` | Consumo e previsão por disciplina |
| GET | `/alerts?as_of=` | Disciplinas em atenção ou críticas |
| GET | `/overallocation?week=2026-W50` | Pessoas acima da capacidade |

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

Cobrem as regras de previsão, status e superalocação, além da importação e dos endpoints com os dados de exemplo.

## Limitações e próximos passos

- Sem autenticação e sem controle de permissões por projeto.
- Previsão linear simples; dá para evoluir para sazonalidade ou escopo replanejado.
- Capacidade semanal fixa em 40 h; falta calendário de feriados e férias.
- Integração direta com ERP ou sistema de apontamento no lugar do CSV.
- Notificações por e-mail ou Slack quando uma disciplina entrar em atenção.
- Histórico de burn semana a semana com gráfico de evolução.

## Fluxo de contribuição

Uma branch por issue e um PR por branch para a `main`, com [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`). Veja [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md).
