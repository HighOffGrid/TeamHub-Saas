# TeamHub SaaS

[![CI](https://github.com/HighOffGrid/TeamHub-Saas/actions/workflows/ci.yml/badge.svg)](https://github.com/HighOffGrid/TeamHub-Saas/actions/workflows/ci.yml)

TeamHub é uma plataforma full-stack multi-tenant para gestão colaborativa de equipes, organizações, projetos e tarefas. O backend é uma API REST em FastAPI e o frontend é uma aplicação React com TypeScript.

- **Backend (este repositório):** https://github.com/HighOffGrid/TeamHub-Saas
- **Frontend:** https://github.com/HighOffGrid/teamhub-frontend

## Demonstração online

- **Frontend:** https://teamhub-frontend-pi.vercel.app
- **API:** https://teamhub-saas.onrender.com
- **Swagger:** https://teamhub-saas.onrender.com/docs
- **Health check:** https://teamhub-saas.onrender.com/health

> A aplicação roda em serviços gratuitos (Render e Neon). Após um período de inatividade, a primeira requisição pode levar alguns segundos, pois a instância e o banco precisam acordar.

## Como testar

1. Acesse o frontend em produção.
2. Crie uma conta. A senha precisa ter no mínimo 8 caracteres e não pode ser trivial.
3. Faça login.
4. Crie uma organização, um projeto e uma tarefa.
5. Recarregue a página: a sessão é renovada automaticamente pelo refresh token.

Use apenas dados fictícios e uma senha exclusiva para testes.

## Stack

| Categoria | Tecnologias |
|---|---|
| Backend | Python, FastAPI, Starlette, Uvicorn |
| Banco de dados e ORM | SQLModel, SQLAlchemy 2, Alembic, PostgreSQL (Neon), SQLite (desenvolvimento e testes) |
| Validação e configuração | Pydantic, Pydantic Settings |
| Segurança | JWT, OAuth2 Password Form, PyJWT, passlib, argon2-cffi |
| Redis | Refresh tokens, rate limiting e broker do Celery |
| Auditoria | Celery ou log estruturado, conforme `AUDIT_MODE` |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Shadcn UI, Axios |
| Testes | Pytest, pytest-cov, httpx |
| Infraestrutura | Docker, Docker Compose, Render, Vercel, Neon, GitHub Actions |

## Funcionalidades

- Cadastro com política de senha e login com JWT.
- Refresh token opaco com rotação atômica e revogação no logout.
- Renovação automática de sessão no frontend.
- Organizações com memberships e papéis (owner, admin, member, viewer).
- Projetos e tarefas com controle de acesso por papel.
- Paginação com `limit` e `offset` nas listagens.
- Rate limiting com Redis em endpoints sensíveis.
- Limite de login por conta (além do limite por IP).
- Auditoria de eventos (cadastro, login, criação e alteração de tarefas).
- Migrations versionadas com Alembic.
- CORS restrito, headers de segurança e documentação automática com Swagger.
- `extra="forbid"` nos schemas de entrada (proteção contra mass assignment).

## Arquitetura

```text
app/
├── main.py
├── core/
│   ├── audit.py
│   ├── celery_app.py
│   ├── config.py
│   ├── database.py
│   ├── rate_limit.py
│   ├── redis.py
│   ├── security.py
│   └── security_headers.py
├── models/
├── routes/
├── schemas/
└── services/
    └── token_store.py

migrations/
└── versions/

tests/
├── audit/
├── auth/
├── memberships/
├── organizations/
├── pagination/
├── performance/
├── projects/
├── rate_limit/
├── security/
└── tasks/
```

## Decisões de projeto

- JWT de curta duração (15 minutos) para rotas protegidas.
- Refresh token opaco de 7 dias, armazenado no Redis **apenas como hash SHA-256**.
- Rotação atômica do refresh token (transação `MULTI/EXEC`): cada token só pode ser usado uma vez, mesmo sob requisições concorrentes.
- Índices compostos em `projects (organization_id, created_at)` e `tasks (project_id, created_at)` para as listagens paginadas.
- Pool de conexões pequeno e `pool_pre_ping`, adequado a bancos serverless que suspendem por inatividade.
- Auditoria com dois modos: Celery (com worker) ou log em stdout, para ambientes sem worker.
- Separação entre schemas da API e models de persistência.
- `extra="forbid"` nos schemas de entrada para bloquear campos não declarados (proteção contra mass assignment).

## Como executar localmente

### Pré-requisitos

- Python 3.12 ou superior.
- Redis em execução.
- SQLite para desenvolvimento ou PostgreSQL.
- Docker e Docker Compose (opcionais).

### 1. Clonar o repositório

```bash
git clone https://github.com/HighOffGrid/TeamHub-Saas.git
cd TeamHub-Saas
```

### 2. Ambiente virtual

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Dependências

```bash
pip install -r requirements.txt
```

### 4. Variáveis de ambiente

Copie `.env.example` para `.env` e ajuste os valores. Veja a tabela de variáveis abaixo.

O arquivo `.env` deve permanecer apenas na sua máquina e nunca ser enviado ao GitHub.

### 5. Migrations

```bash
alembic upgrade head
```

### 6. Iniciar a API

```bash
uvicorn app.main:app --reload
```

- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### 7. Worker do Celery (opcional)

Necessário apenas com `AUDIT_MODE=celery`:

```bash
celery -A app.core.celery_app worker --loglevel=info
```

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | obrigatória | Connection string do banco. URLs postgres:// e postgresql:// são convertidas para o driver psycopg v3. |
| `SECRET_KEY` | obrigatória | Chave de assinatura do JWT. Mínimo de 32 caracteres. Use um valor forte e único.|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis para tokens, rate limit e Celery |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Validade do access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Validade do refresh token |
| `ALLOWED_ORIGINS` | localhost 3000 e 5173 | Origens CORS permitidas (lista separada por vírgula ou JSON) |
| `RATE_LIMIT_ENABLED` | `true` | Liga o rate limiting |
| `RATE_LIMIT_FAIL_OPEN` | `true` | Permite requisições se o Redis falhar |
| `TRUST_PROXY_HEADERS` | `false` | Confia em `X-Forwarded-For`. Use `true` apenas atrás de proxy confiável |
| `AUDIT_MODE` | `celery` | `celery` enfileira eventos; `log` escreve em stdout |
| `DB_POOL_SIZE` | `5` | Conexões no pool |
| `DB_MAX_OVERFLOW` | `5` | Conexões extras sob carga |
| `DB_POOL_RECYCLE` | `300` | Segundos até reciclar uma conexão |

## Deploy

| Serviço | Plataforma | Observações |
|---|---|---|
| API | Render | `TRUST_PROXY_HEADERS=true`, `AUDIT_MODE=log`, `ALLOWED_ORIGINS` com a URL do frontend |
| Banco | Neon (PostgreSQL) | `DATABASE_URL` com `sslmode=require` |
| Redis | Redis gerenciado | `REDIS_URL` acessível pelo Render |
| Frontend | Vercel | `VITE_API_URL` apontando para a API |

No Render, o start command executa `alembic upgrade head` antes de iniciar a API, então as migrations são aplicadas a cada deploy.

## Docker

```bash
docker compose up --build
docker compose down
```

## Autenticação

O projeto usa OAuth2 Password Form no login, JWT bearer de curta duração para a API e refresh token opaco com rotação.

### Registro

```http
POST /api/v1/auth/register
Content-Type: application/json
```

```json
{
  "name": "Test User",
  "email": "user@example.com",
  "password": "Str0ng-Pass-2026"
}
```

Regras de senha: de 8 a 128 caracteres, sem repetir um único caractere, sem senhas comuns e sem conter o nome do e-mail.

### Login

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded
```

```text
username=user@example.com&password=Str0ng-Pass-2026
```

Resposta:

```json
{
  "access_token": "<jwt>",
  "refresh_token": "<opaque-refresh-token>",
  "token_type": "bearer"
}
```

### Refresh

```http
POST /api/v1/auth/refresh
Content-Type: application/json
```

```json
{ "refresh_token": "<opaque-refresh-token>" }
```

A rotação invalida o token anterior e devolve um novo par. Reutilizar um token já consumido retorna `401`.

### Logout

```http
POST /api/v1/auth/logout
Content-Type: application/json
```

```json
{ "refresh_token": "<opaque-refresh-token>" }
```

### Rotas protegidas

```http
Authorization: Bearer <jwt>
```

A documentação completa dos endpoints está no Swagger, em `/docs`.

## Paginação

```http
GET /api/v1/organizations?limit=20&offset=0
GET /api/v1/projects?organization_id=<id>&limit=20&offset=0
GET /api/v1/tasks?project_id=<id>&limit=20&offset=0
```

O `limit` máximo é 200.

## Rate limiting

Limites por IP, com janela de 60 segundos:

| Endpoint | Limite |
|---|---|
| `POST /api/v1/auth/register` | 3 |
| `POST /api/v1/auth/login` | 5 |
| `POST /api/v1/auth/refresh` | 30 |

Ao exceder, a API retorna `429 Too Many Requests`.

Além do limite por IP, o login possui limite por conta (via `LoginAttemptTracker`).

## Migrations

```bash
alembic revision --autogenerate -m "descricao_da_migration"
alembic upgrade head
alembic downgrade -1
```

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
ruff check .
ruff format .
pytest --cov=app --cov-report=term-missing
```

O CI executa lint, checagem de formatação e testes com piso de cobertura em todo push e pull request.

## Testes

```bash
pytest -q
pytest --cov=app --cov-report=term-missing
```

Por domínio:

```bash
pytest tests/auth -q
pytest tests/security -q
pytest tests/pagination -q
pytest tests/rate_limit -q
```

A suíte tem 125 testes e roda no GitHub Actions com Redis 7.

## Segurança

- Senhas protegidas com Argon2 e política mínima de força.
- JWT de curta duração; refresh token opaco, com hash no Redis, rotação atômica e revogação no logout.
- Controle de acesso por papel (RBAC) e checagem de pertencimento à organização em projetos e tarefas.
- Validação de entrada e saída com Pydantic.
- `extra="forbid"` nos schemas de entrada para bloquear mass assignment.
- Rate limiting com Redis em registro, login e refresh.
- Limite de login por conta, além do limite por IP.
- CORS restrito a origens, métodos e cabeçalhos explícitos.
- Headers de segurança: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Strict-Transport-Security` e `Cache-Control: no-store`.
- Segredos somente em variáveis de ambiente.
- Eventos de auditoria para ações sensíveis.

## Limitações conhecidas

- O access token continua válido até expirar (15 minutos) após o logout, pois não há denylist de JWT.
- O refresh token não tem detecção de reutilização com revogação em cadeia.
- O Swagger é público no ambiente de demonstração.
- Os planos gratuitos do Render e do Neon causam cold start na primeira requisição.
- Com `AUDIT_MODE=celery`, é necessário um worker em execução. Na demonstração online a auditoria usa `AUDIT_MODE=log`.

## Próximos passos

- Detecção de reutilização de refresh token.
- Worker do Celery em produção, se for necessário processamento assíncrono.