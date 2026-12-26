# Aegis Ledger

[Português do Brasil](#português-do-brasil) · [English](#english)

## Português do Brasil

Aegis Ledger é uma API HTTP de simulação bancária desenvolvida como projeto de portfólio para cadastrar usuários, gerenciar contas e registrar depósitos, saques e transferências em PostgreSQL. Em um ambiente local, cadastre um usuário, entre com CPF e senha e use o token para criar uma conta e consultar o saldo.

### Arquitetura e stack

- [Rotas FastAPI](app/api/routes) recebem os pedidos HTTP, validam os dados com Pydantic e chamam os [casos de uso](app/use_cases). Os [repositórios](app/repository) usam sessões SQLAlchemy e psycopg2 para persistir dados em PostgreSQL. O Uvicorn executa a aplicação.
- Uma transferência passa pela autenticação, valida a conta de origem e atualiza os saldos e o registro da transação. O fluxo usa bloqueios de linhas do PostgreSQL e grava o resultado de idempotência na mesma transação de banco. [Caso de uso](app/use_cases/transaction.py) · [Repositório](app/repository/transaction.py).
- [Redis](app/core/lifespan.py) mantém os contadores do limite de requisições por IP. O [Alembic](migrations/env.py) aplica o histórico de migrações no banco selecionado pela configuração, incluindo usuários, contas, transações, papéis e chaves de idempotência. O [Poetry](pyproject.toml) instala as dependências do [lockfile](poetry.lock).

### Instalação e execução

Execute na raiz de uma cópia local do repositório. Para o caminho abaixo, use Python 3.14, Poetry 2.x (a CI usa 2.5.1), Docker com Compose v2 e curl. O Compose fornece PostgreSQL 17 e Redis 7. Preserve qualquer `.env` local existente.

```sh
test -f .env || cp .env.example .env
poetry install --with dev,security --no-root
```

Edite o `.env` conforme a tabela. Para executar a API no host, use `localhost:5432` no `DB_URL`, `localhost:5433` no `DB_URL_TEST` e `redis://localhost:6379/0` no `REDIS_URL`. Use `main_test` como nome do banco de teste. As credenciais nas URLs devem corresponder às do PostgreSQL.

```sh
docker compose up -d postgresql redis
docker compose exec postgresql pg_isready -h 127.0.0.1
docker compose exec redis redis-cli ping
TEST_MODE=false poetry run alembic upgrade head
TEST_MODE=false poetry run uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Aguarde o PostgreSQL aceitar conexões e o Redis retornar `PONG` antes da migração. Em outro terminal, consulte `curl -fsS http://127.0.0.1:8000/health/detailed`. O HTTP 200 indica PostgreSQL e Redis saudáveis. Abra o Swagger UI em [localhost:8000/docs](http://127.0.0.1:8000/docs) ou consulte `/openapi.json`.

Para executar também a API em Docker, ajuste o `.env` para `postgresql:5432` no `DB_URL`, `postgresql-test:5432/main_test` como host, porta e banco de teste, e `redis://redis:6379/0`. Execute `docker compose up -d postgresql redis` e repita as verificações de prontidão acima. Com `TEST_MODE=false`, execute `docker compose build app`, `docker compose run --rm --no-deps app alembic upgrade head` e `docker compose up -d app`. A API usa a porta publicada 8000. O [Compose de desenvolvimento](docker-compose.yml) usa [Dockerfile](Dockerfile), bind mount e recarga automática, e oferece pgAdmin opcional na porta 5050 mediante configuração de `PGADMIN_DEFAULT_EMAIL` e `PGADMIN_DEFAULT_PASSWORD`. Encerre com `docker compose down` para preservar os volumes nomeados.

> **Volumes existentes:** o projeto Compose agora usa o nome `aegis-ledger` por padrão. Para reutilizar volumes de uma instalação anterior, confirme o nome do projeto antigo com `docker compose ls -a` e `docker volume ls`, encerre a stack antiga sem `--volumes` e informe o nome antigo em `COMPOSE_PROJECT_NAME` no seu `.env` local ou com `docker compose -p NOME_ANTIGO`. Não remova volumes antes de fazer backup.

### Configuração

O [Settings](app/config/settings.py) lê o `.env` da raiz e dá prioridade às variáveis do processo. Substitua os marcadores do [.env.example](.env.example) por valores locais e mantenha as credenciais fora do Git.

| Variáveis | Uso e padrão |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Inicialização dos volumes do Compose. Defina usuário, senha e banco principal antes da primeira execução. O serviço de teste usa `main_test`. |
| `DB_URL`, `DB_URL_TEST`, `TEST_MODE` | URL principal obrigatória no formato `postgresql+psycopg2://USUARIO:SENHA@HOST:PORTA/BANCO`. `TEST_MODE=false` por padrão. Com `true`, Alembic e a API exigem e usam `DB_URL_TEST`. |
| `REDIS_URL`, `REDIS_MAX_CONNECTIONS` | URL obrigatória e limite do pool, padrão 10. |
| `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE` | Chave JWT obrigatória, algoritmo padrão `HS256` e validade padrão de 30 minutos. Use uma chave aleatória própria. |
| `APP_NAME`, `ENVIRONMENT`, `DEBUG`, `LOG_LEVEL` | Padrões `Aegis Ledger`, `development`, `false` e `INFO`. Ambientes aceitos: `development`, `testing`, `production`. |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW`, `RATE_LIMIT_FAIL_OPEN` | Padrões `true`, 100, 60 segundos e `false`. Use `RATE_LIMIT_REQUESTS` no plural, conforme o exemplo versionado. |

### Uso da API

Use dados sintéticos e siga o fluxo em `/docs`. O campo `type` das respostas de erro mantém o namespace legado para preservar a compatibilidade do contrato HTTP.

1. Envie `POST /user/register` com `name`, `cpf` e `password`. Guarde o UUID `id` retornado no HTTP 201.
2. Envie `POST /user/login` com os mesmos `cpf` e `password`. Use o `access_token` da resposta HTTP 200 no cabeçalho `Authorization: Bearer TOKEN` das rotas protegidas.
3. Envie `POST /account/create` com `name`, `balance` (por exemplo, `"100.00"`) e `user_id` do cadastro. O campo `user_id` é exigido no corpo e a API usa o usuário autenticado como titular. Guarde o `id` da conta retornado no HTTP 201 e use-o em `GET /account/balance/{id}`.
4. Envie `POST /transaction/deposit/{source_account_id}` com o UUID da conta no caminho e no campo `source_account_id` do corpo, `destination_account_id: null` e `amount: "25.00"`. Envie um UUID novo em `Idempotency-Key`. O HTTP 200 traz a transação. Em uma tentativa da mesma operação, reutilize a chave e os mesmos dados. A resposta repetida inclui `Idempotency-Replayed: true`. Usar a mesma chave do usuário com outros dados efetivos retorna 409.

| Rotas | Acesso e comportamento |
| --- | --- |
| `GET /user/{user_id}`, `DELETE /user/delete/{user_id}` | Bearer do próprio usuário. |
| `GET /account/{id}`, `GET /account/balance/{id}`, `PUT /account/update-name`, `DELETE /account/delete/{id}` | Bearer do titular. A renomeação recebe `id` e `name`. |
| `POST /transaction/{deposit,withdraw,transfer}/{source_account_id}` | Bearer e UUID em `Idempotency-Key`. Para saque, use destino nulo. Para transferência, informe o UUID do destino. O UUID de origem efetivo vem do caminho. O valor deve ser positivo, com até 10 dígitos e 2 casas decimais. Saldo insuficiente retorna 422. |
| `POST /statement/{id}` | Bearer do titular da conta. Envie `account_id`, `type`, `start_date` e `end_date`. O ID efetivo vem do caminho. Envie `null` nos campos de filtro sem valor, ou use `deposit`, `withdraw` ou `transfer` para o tipo e datas ISO 8601 para o intervalo. Retorna saldo atual e transações. |
| `GET /admin/users`, `GET /admin/accounts`, `GET /admin/transactions` | Bearer com papel administrativo. Cada coleção permite consulta por UUID e listagem com `offset` (padrão 0) e `limit` (padrão 20, até 100). |
| `GET /health/`, `GET /health/detailed` | Sem autenticação. A primeira responde com o estado da aplicação. A segunda verifica PostgreSQL e Redis e retorna 503 se algum falhar. |

### Testes, CI/CD e segurança

Use exclusivamente o PostgreSQL descartável de teste. A fixture global executa `TRUNCATE ... CASCADE` em usuários, contas, transações e chaves de idempotência após cada teste. O cliente de testes usa Redis simulado. Mantenha a URL de Redis configurada. Antes de migrar ou rodar o pytest no host, confirme que o valor efetivo de `DB_URL_TEST` aponta para o banco descartável `main_test` em `localhost:5433`. Uma variável exportada no terminal tem prioridade sobre o `.env`.

```sh
docker compose up -d postgresql-test
docker compose exec postgresql-test pg_isready -h 127.0.0.1
ENVIRONMENT=testing TEST_MODE=true poetry run alembic upgrade head
poetry run pytest -q
```

O pytest configura `ENVIRONMENT=testing` e `TEST_MODE=true`. A suíte cobre autenticação, permissões, rotas, repositórios, idempotência, fluxos de ponta a ponta e validação de SBOM. [Fixtures](tests/conftest.py) · [Testes](tests).

- [CI](.github/workflows/ci.yml) roda em pushes para `main` e `develop` que correspondam aos filtros de caminhos e em todos os pull requests destinados a essas branches. Executa actionlint, Ruff, Bandit, pip-audit, verificações de proveniência e de release, migrações e pytest. Os limiares configurados são 95% para a aplicação e 100% de linhas e ramos para o validador de SBOM.
- [Delivery](.github/workflows/cd.yml) depende de CI bem-sucedida em push para `main` no próprio repositório. Cria imagens AMD64 e ARM64 com [Dockerfile.delivery](Dockerfile.delivery), executa [smoke tests isolados](scripts/smoke_test.sh) com [Compose dedicado](docker-compose.smoke.yml), valida SBOM CycloneDX e aplica a política Trivy antes de publicar no GHCR. Após publicar, verifica os digests e a proveniência BuildKit, assina as imagens e atesta os SBOMs com Cosign.
- [Verificação de release](.github/workflows/verify-release.yml) roda após Delivery elegível ou por acionamento manual. Verifica assinaturas, SBOM e proveniência e gera evidências em artefatos do workflow. A CD e a verificação privilegiada executam somente no repositório canônico `spider97s/aegis-ledger`. As Actions são fixadas por SHA; a CD não importa caches compartilhados explicitamente configurados. O Dependabot propõe atualizações de Actions na `develop`, sujeitas a revisão humana. O repositório contém automação de entrega de imagens. A implantação em um ambiente de execução não está configurada.

As senhas são armazenadas como hashes Passlib `sha256_crypt`. As rotas protegidas usam JWT e as rotas administrativas validam o papel. O limite por IP retorna 429 ao exceder a cota e, por padrão, 503 se o Redis falhar durante a verificação. A imagem de entrega usa UID/GID 10001. O Compose de smoke remove capabilities e define `no-new-privileges`. As exceções da [política Trivy](security/trivy-policy.json) têm escopo e expiração definidos e se destinam a desenvolvimento e validação.

### Limitações

O repositório contém a API. O Swagger UI serve para explorar o contrato HTTP. Não há aplicação web para clientes, integração com redes de pagamento ou fluxo de cadastro administrativo pela API. Use dados sintéticos em ambiente restrito. A inicialização dos contêineres exige uma etapa separada para aplicar as migrações.

### Licença e manutenção

O código autoral do Aegis Ledger é disponibilizado sob a [Apache License 2.0](LICENSE). Copyright (c) 2026 Antônio Vinícius Soares de Novais. Consulte [NOTICE](NOTICE) e [avisos de terceiros](THIRD_PARTY_NOTICES.md) para informações de atribuição e licenças dos demais componentes. O repositório oficial é mantido individualmente; consulte a [política de contribuições](CONTRIBUTING.md) e a [política de segurança](SECURITY.md).

## English

Aegis Ledger is a banking simulation HTTP API developed as a portfolio project for registering users, managing accounts, and recording deposits, withdrawals, and transfers in PostgreSQL. Locally, register a user, sign in with a CPF and password, and use the token to create an account and check its balance.

### Architecture and stack

- [FastAPI routes](app/api/routes) validate HTTP input with Pydantic and call the [use cases](app/use_cases). The [repositories](app/repository) use SQLAlchemy sessions and psycopg2 to persist data in PostgreSQL. Uvicorn serves the application.
- A transfer goes through authentication, checks the source account, and updates balances and the transaction record. The flow uses PostgreSQL row locks and stores the idempotency result in the same database transaction. [Use case](app/use_cases/transaction.py) · [Repository](app/repository/transaction.py).
- [Redis](app/core/lifespan.py) stores per-IP rate-limit counters. [Alembic](migrations/env.py) applies the migration history to the configured database, including users, accounts, transactions, roles, and idempotency keys. [Poetry](pyproject.toml) installs dependencies from the [lockfile](poetry.lock).

### Installation and operation

Run from the root of a local checkout of the repository. The steps below use Python 3.14, Poetry 2.x (CI uses 2.5.1), Docker with Compose v2, and curl. Compose supplies PostgreSQL 17 and Redis 7. Preserve any existing local `.env`.

```sh
test -f .env || cp .env.example .env
poetry install --with dev,security --no-root
```

Edit `.env` using the table below. To run the API on the host, use `localhost:5432` in `DB_URL`, `localhost:5433` in `DB_URL_TEST`, and `redis://localhost:6379/0` in `REDIS_URL`. Use `main_test` as the test database name. The URL credentials must match the PostgreSQL credentials.

```sh
docker compose up -d postgresql redis
docker compose exec postgresql pg_isready -h 127.0.0.1
docker compose exec redis redis-cli ping
TEST_MODE=false poetry run alembic upgrade head
TEST_MODE=false poetry run uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Wait for PostgreSQL to accept connections and for Redis to return `PONG` before migrating. In another terminal, run `curl -fsS http://127.0.0.1:8000/health/detailed`. HTTP 200 indicates healthy PostgreSQL and Redis connections. Open Swagger UI at [localhost:8000/docs](http://127.0.0.1:8000/docs) or read `/openapi.json`.

To run the API in Docker too, set `DB_URL` to use `postgresql:5432`, set the test database host, port and name to `postgresql-test:5432/main_test`, and use `redis://redis:6379/0`. Run `docker compose up -d postgresql redis` and repeat the readiness checks above. With `TEST_MODE=false`, run `docker compose build app`, `docker compose run --rm --no-deps app alembic upgrade head`, and `docker compose up -d app`. The API publishes port 8000. The [development Compose file](docker-compose.yml) uses the [Dockerfile](Dockerfile), a bind mount, and auto-reload. It offers optional pgAdmin on port 5050 with `PGADMIN_DEFAULT_EMAIL` and `PGADMIN_DEFAULT_PASSWORD` configured. Run `docker compose down` to stop services and preserve named volumes.

> **Existing volumes:** Compose now defaults to the project name `aegis-ledger`. To reuse volumes from a previous installation, confirm the old project name with `docker compose ls -a` and `docker volume ls`, stop the old stack without `--volumes`, and set the old name in `COMPOSE_PROJECT_NAME` in your local `.env` or use `docker compose -p OLD_NAME`. Do not remove volumes before taking a backup.

### Configuration

[Settings](app/config/settings.py) reads the root `.env` and gives precedence to process environment variables. Replace [.env.example](.env.example) placeholders with local values and keep credentials out of Git.

| Variables | Purpose and defaults |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Initialize Compose database volumes. Set a username, password, and primary database name before first startup. The test service uses `main_test`. |
| `DB_URL`, `DB_URL_TEST`, `TEST_MODE` | Required primary URL in the form `postgresql+psycopg2://USER:PASSWORD@HOST:PORT/DATABASE`. `TEST_MODE` defaults to `false`. With `true`, Alembic and the API require and use `DB_URL_TEST`. |
| `REDIS_URL`, `REDIS_MAX_CONNECTIONS` | Required Redis URL and pool limit, which defaults to 10. |
| `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE` | Required JWT key, default algorithm `HS256`, and default lifetime of 30 minutes. Generate your own random key. |
| `APP_NAME`, `ENVIRONMENT`, `DEBUG`, `LOG_LEVEL` | Defaults are `Aegis Ledger`, `development`, `false`, and `INFO`. Accepted environments are `development`, `testing`, and `production`. |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW`, `RATE_LIMIT_FAIL_OPEN` | Defaults are `true`, 100, 60 seconds, and `false`. Use the plural `RATE_LIMIT_REQUESTS`, as in the tracked example. |

### API usage

Use synthetic data and follow this flow in `/docs`. The error response `type` field retains the legacy namespace to preserve HTTP contract compatibility.

1. Send `POST /user/register` with `name`, `cpf`, and `password`. Save the UUID `id` from the HTTP 201 response.
2. Send `POST /user/login` with the same `cpf` and `password`. Use `access_token` from the HTTP 200 response in the `Authorization: Bearer TOKEN` header on protected routes.
3. Send `POST /account/create` with `name`, `balance` (for example, `"100.00"`), and the registered `user_id`. The schema requires `user_id` and the API uses the authenticated user as owner. Save the account `id` from the HTTP 201 response and pass it to `GET /account/balance/{id}`.
4. Send `POST /transaction/deposit/{source_account_id}` with the account UUID in the URL and in the body field `source_account_id`, along with `destination_account_id: null` and `amount: "25.00"`. Send a new UUID as `Idempotency-Key`. HTTP 200 returns the transaction. For a retry of the same operation, reuse the key and data. A replay includes `Idempotency-Replayed: true`. Reusing the user's key with different effective inputs returns 409.

| Routes | Access and behavior |
| --- | --- |
| `GET /user/{user_id}`, `DELETE /user/delete/{user_id}` | Bearer token for the matching user. |
| `GET /account/{id}`, `GET /account/balance/{id}`, `PUT /account/update-name`, `DELETE /account/delete/{id}` | Account owner's bearer token. Rename takes `id` and `name`. |
| `POST /transaction/{deposit,withdraw,transfer}/{source_account_id}` | Bearer token and UUID `Idempotency-Key`. Use a null destination for withdrawals and a destination UUID for transfers. The effective source UUID comes from the path. Amounts must be positive, with up to 10 digits and 2 decimal places. Insufficient funds returns 422. |
| `POST /statement/{id}` | Account owner’s bearer token. Send `account_id`, `type`, `start_date`, and `end_date`. The effective ID comes from the path. Send `null` for unused filters, or use `deposit`, `withdraw`, or `transfer` for the type and ISO 8601 dates for the range. Returns the current balance and transactions. |
| `GET /admin/users`, `GET /admin/accounts`, `GET /admin/transactions` | Bearer token with the admin role. Each collection supports lookup by UUID and listing with `offset` (default 0) and `limit` (default 20, maximum 100). |
| `GET /health/`, `GET /health/detailed` | Public endpoints. The first reports application status. The second checks PostgreSQL and Redis and returns 503 if either fails. |

### Testing, CI/CD, and security

Use a disposable test PostgreSQL database. The global fixture runs `TRUNCATE ... CASCADE` on users, accounts, transactions, and idempotency keys after each test. The test client mocks Redis. Keep the Redis URL configured. Before migrating or running pytest on the host, confirm that the effective `DB_URL_TEST` points to the disposable `main_test` database at `localhost:5433`. An exported shell variable takes precedence over `.env`.

```sh
docker compose up -d postgresql-test
docker compose exec postgresql-test pg_isready -h 127.0.0.1
ENVIRONMENT=testing TEST_MODE=true poetry run alembic upgrade head
poetry run pytest -q
```

Pytest sets `ENVIRONMENT=testing` and `TEST_MODE=true`. The suite covers authentication, permissions, routes, repositories, idempotency, end-to-end flows, and SBOM validation. [Fixtures](tests/conftest.py) · [Tests](tests).

- [CI](.github/workflows/ci.yml) runs on pushes to `main` and `develop` that match its path filters and on all pull requests targeting those branches. It runs actionlint, Ruff, Bandit, pip-audit, provenance and release checks, migrations, and pytest. The configured coverage gates are 95% for the application and 100% line and branch coverage for the SBOM validator.
- [Delivery](.github/workflows/cd.yml) follows successful CI for a push to `main` in the same repository. It builds AMD64 and ARM64 images with [Dockerfile.delivery](Dockerfile.delivery), runs [isolated smoke tests](scripts/smoke_test.sh) using [dedicated Compose services](docker-compose.smoke.yml), validates CycloneDX SBOMs, and applies the Trivy policy before publishing to GHCR. After publishing, it verifies digests and BuildKit provenance, signs images, and attests SBOMs with Cosign.
- [Release Verification](.github/workflows/verify-release.yml) runs after an eligible Delivery run or by manual dispatch. It verifies signatures, SBOMs, and provenance and uploads evidence as workflow artifacts. Delivery and privileged verification run only in the canonical `spider97s/aegis-ledger` repository. Actions are pinned by SHA; CD does not import explicitly configured shared caches. Dependabot proposes Actions updates against `develop` for human review. The repository automates image delivery. Deployment to a running environment is unconfigured.

Passwords are stored as Passlib `sha256_crypt` hashes. Protected routes use JWTs and admin routes check the user's role. The per-IP rate limiter returns 429 when the quota is exceeded and defaults to 503 if Redis fails during the check. The delivery image uses UID/GID 10001. Smoke Compose drops capabilities and sets `no-new-privileges`. The [Trivy policy](security/trivy-policy.json) scopes exceptions to development and validation and sets expiration dates.

### Limitations

The repository contains the API. Swagger UI provides an interactive view of its HTTP contract. There is no customer web app, payment network integration, or admin registration flow through the API. Use synthetic data in a restricted environment. Container startup requires a separate migration step.

### License and maintenance

The original Aegis Ledger code is licensed under the [Apache License 2.0](LICENSE). Copyright (c) 2026 Antônio Vinícius Soares de Novais. See [NOTICE](NOTICE) and the [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and other components’ licenses. The official repository is individually maintained; see the [contribution policy](CONTRIBUTING.md) and [security policy](SECURITY.md).
