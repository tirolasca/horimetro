# Guia de deploy

> Estado de validação: a stack foi testada localmente (API real com Alembic, PostgreSQL, importação e login) e os arquivos YAML têm sintaxe válida. **Os Dockerfiles, o `docker-compose.prod.yml`, o Caddy e o `render.yaml` ainda não foram executados em um ambiente com Docker/Render.** A primeira execução do workflow de CI (job `docker`) é a validação automatizada dessa parte.

## Opção A: servidor próprio com Docker Compose (recomendada)

Requisitos: um servidor Linux com Docker 24+ e Compose v2, um domínio apontando para o IP do servidor e as portas 80 e 443 liberadas.

```bash
git clone https://github.com/tirolasca/horimetro && cd horimetro
cp .env.example .env
# edite .env: DOMAIN, SECRET_KEY (openssl rand -hex 32), POSTGRES_PASSWORD (openssl rand -hex 24),
# BOOTSTRAP_ADMIN_EMAIL e BOOTSTRAP_ADMIN_PASSWORD
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

1. A API aplica as migrations ao iniciar e cria a organização e o administrador definidos em `BOOTSTRAP_*` se ainda não houver usuários.
2. O Caddy emite o certificado HTTPS automaticamente para `DOMAIN` (precisa de DNS correto e portas 80/443 abertas).
3. Entre em `https://SEU_DOMINIO`, **troque a senha do administrador** (a API já aceita `POST /auth/password`) e depois remova `BOOTSTRAP_ADMIN_PASSWORD` do `.env`.
4. Crie os demais usuários em **Usuários** (como administrador) ou pela CLI:

```bash
docker compose -f docker-compose.prod.yml exec backend python -m app.cli create-user --org "Minha Empresa" --email gestor@empresa.com --name "Gestor" --role manager
```

### Atualizar

```bash
git pull && docker compose -f docker-compose.prod.yml up -d --build
```

As migrations pendentes são aplicadas automaticamente ao subir a API.

### Backup e restauração

```bash
./scripts/backup-db.sh                                   # gera backups/horimetro-AAAAMMDD-HHMM.sql.gz
gunzip -c backups/ARQUIVO.sql.gz | docker compose -f docker-compose.prod.yml exec -T db psql -U horimetro horimetro
```

Agende o backup (cron) e copie os arquivos para fora do servidor. **Teste a restauração antes de depender dela.**

## Opção B: Render

O `render.yaml` descreve um PostgreSQL, a API (Docker) e o site estático. Não foi validado; confira planos, limites e preços atuais no Render antes de aplicar.

1. Crie um Blueprint apontando para o repositório.
2. Preencha as variáveis marcadas como manuais: `BOOTSTRAP_*`, `CORS_ORIGINS` (URL do site) e `VITE_API_URL` (URL da API, sem barra final).
3. Faça o deploy, entre com o administrador e troque a senha.

Atenção: `VITE_API_URL` é lido na **build** do frontend; se a URL da API mudar, refaça o deploy do site.

## Imagens publicadas (GHCR)

Ao criar uma tag `vX.Y.Z`, o workflow **Release** publica `ghcr.io/tirolasca/horimetro-backend` e `ghcr.io/tirolasca/horimetro-frontend`. Para usá-las, troque `build:` por `image:` no compose de produção.

```bash
git tag -a v2.0.0 -m "Horímetro v2.0.0" && git push origin v2.0.0
```

## Checklist antes de usar com dados reais

- [ ] `SECRET_KEY` e `POSTGRES_PASSWORD` fortes e guardados em um gerenciador de segredos
- [ ] Senha do administrador inicial trocada e `BOOTSTRAP_ADMIN_PASSWORD` removida do `.env`
- [ ] HTTPS funcionando e a porta do PostgreSQL **não** exposta (o compose de produção não a publica)
- [ ] Backup automático agendado e restauração testada
- [ ] Servidor com atualizações de segurança automáticas e firewall (somente 80, 443 e SSH)
- [ ] Monitoramento do endpoint `/health` e dos logs (JSON, um evento por linha)
- [ ] Política de privacidade e termos de uso definidos, se houver dados pessoais de terceiros
- [ ] Ciência das limitações listadas em "Segurança" no README (sem 2FA nem recuperação de senha)

## Escala

A API é stateless, mas o limitador de tentativas de login é por processo. Com mais de uma réplica, use um limitador compartilhado antes de escalar horizontalmente. O SQLite não é indicado para produção; use PostgreSQL.
