# Roteiro de branches, commits e PRs

Um PR por issue, sempre da branch para a `main`. Mensagens no padrão Conventional Commits.

| # | Branch | Conteúdo | Commits |
|---|---|---|---|
| 1 | `chore/setup-projeto` | README inicial, template de PR, este roteiro | `chore: template de pull request` · `docs: README inicial com problema e escopo` · `docs: roteiro de branches e commits` |
| 2 | `feat/modelos-e-importacao-csv` | Banco, modelos, importação de CSV e rotas `/import` | `chore(backend): dependências e configuração do banco` · `feat(backend): modelos de projeto, orçamento, pessoa e apontamento` · `feat(backend): importação de CSV com validação por linha` · `feat(backend): rotas de importação e app FastAPI` |
| 3 | `feat/burn-previsao-alertas` | Regras de burn, previsão, alertas e superalocação | `feat(backend): cálculo de consumo, previsão de estouro e superalocação` · `test(backend): cobre regras de burn, status e superalocação` · `feat(backend): consultas de analytics` · `feat(backend): rotas de projetos, burn, alertas e superalocação` |
| 4 | `feat/dados-de-exemplo-e-testes-api` | CSVs de exemplo, script de carga e testes de API | `feat: dados de exemplo de orçamento e apontamentos` · `feat: script de carga dos dados de exemplo` · `test(backend): testes de API com dados de exemplo` |
| 5 | `feat/dashboard` | Frontend React: horímetro, barras, alertas, upload | `chore(frontend): projeto Vite com React e TypeScript` · `feat(frontend): cliente da API` · `feat(frontend): tema visual e animações` · `feat(frontend): dashboard com horímetro, alertas e importação` |
| 6 | `chore/docker` | Dockerfiles, nginx e `docker-compose.yml` | `chore(backend): Dockerfile` · `chore(frontend): Dockerfile com nginx` · `chore: docker compose para backend e frontend` |
| 7 | `docs/readme-final` | README completo | `docs: README com instalação, API e próximos passos` |

O script `git-history.sh` executa essa sequência automaticamente.

## Comandos de cada ciclo

```bash
git switch main && git pull
git switch -c feat/burn-e-previsao
# ... trabalhe e faça commits pequenos ...
git push -u origin feat/burn-e-previsao
gh pr create --fill --base main     # ou abra pelo GitHub
# após o merge:
git switch main && git pull && git branch -d feat/burn-e-previsao
```

## Fechamento

Depois do último merge, crie a tag e a release:

```bash
git tag -a v1.0.0 -m "Horímetro v1.0.0"
git push origin v1.0.0
```
