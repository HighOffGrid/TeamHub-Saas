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
5. Edite o status de uma tarefa e, em seguida, exclua-a.
6. Na tela de membros, convide um e-mail já cadastrado e depois um inexistente, para ver o tratamento de erro.
7. Recarregue a página: a sessão é renovada automaticamente pelo refresh token.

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
| Qualidade | Ruff (lint e formatação) |
| Infraestrutura | Docker, Docker Compose, Render, Vercel, Neon, GitHub Actions |

## Funcionalidades

- Cadastro com política de senha e login com JWT.
- Refresh token opaco com rotação atômica e revogação no logout.
- Renovação automática de sessão no frontend.
- Organizações com memberships e papéis (owner, admin, member, viewer).
- Convite de membros por e-mail, com listagem e alteração de papel.
- Projetos e tarefas com criação, edição e exclusão, sujeitas a controle de acesso por papel.
- Paginação com `limit` e `offset` nas listagens.
- Rate limiting com Redis em endpoints sensíveis.
- Limite de login por conta (além do limite por IP).
- Auditoria de eventos (cadastro, login, criação e alteração de tarefas).
- Mensagens de erro da API em português do Brasil, inclusive nos erros de validação (422).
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
│   ├── deps.py
│   ├── rate_limit.py
│   ├── redis.py
│   ├── security.py
│   ├── security_headers.py
│   └── validation.py
├── dependencies/
│   └── permissions.py
├── models/
├── routes/
├── schemas/
└── services/
    ├── membership_service.py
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
- Autorização centralizada em `dependencies/permissions.py` e `core/deps.py`, para que as rotas não repitam regras de papel.
- `GET /organizations/{id}` responde `404` a quem não é membro, para não revelar a existência de organizações de terceiros. Operações de escrita respondem `403`.
- Índices compostos em `projects (organization_id, created_at)` e `tasks (project_id, created_at)` para as listagens paginadas.
- Pool de conexões pequeno e `pool_pre_ping`, adequado a bancos serverless que suspendem por inatividade.
- Auditoria com dois modos: Celery (com worker) ou log em stdout, para ambientes sem worker.
- Separação entre schemas da API e models de persistência.
- `extra="forbid"` nos schemas de entrada para bloquear campos não declarados (proteção contra mass assignment).

## Contrato de erros

Todas as mensagens de erro são retornadas em português. O formato depende da origem do erro:

```json
// 401, 403, 404, 409 e demais erros de negócio
{ "detail": "Organização não encontrada" }

// 422: validação de entrada
{
  "detail": [
    { "type": "missing", "loc": ["body", "name"], "msg": "Campo obrigatório" }
  ]
}

// 429: limite de requisições (com o cabeçalho Retry-After, em segundos)
{ "detail": "Limite de taxa excedido" }
```

Os erros 422 passam por um handler global de `RequestValidationError` (`app/core/validation.py`). Ele traduz o `msg` a partir do campo `type` do Pydantic, interpolando os limites do contexto (por exemplo, `min_length`), e preserva o formato `detail` do FastAPI. A resposta traz apenas `type`, `loc` e `msg`: o campo `input` é omitido de propósito, para que a API nunca devolva dados enviados pelo cliente, como senhas.

Mensagens de validadores próprios (`@field_validator`, `raise ValueError`) são escritas diretamente em português nos schemas.

Os testes comparam o texto das mensagens. Ao alterar uma, atualize o teste correspondente.

## API em resumo

Todas as rotas usam o prefixo `/api/v1`. O detalhamento completo está no Swagger, em `/docs`.

| Recurso | Rotas |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout` |
| Usuário | `GET /users/me` |
| Organizações | `POST /organizations/`, `GET /organizations`, `GET /organizations/{id}`, `PATCH /organizations/{id}`, `DELETE /organizations/{id}` |
| Memberships | `POST /organizations/{id}/memberships`, `GET /organizations/{id}/memberships`, `PATCH /memberships/{id}`, `DELETE /memberships/{id}` |
| Projetos | `POST /projects`, `GET /projects?organization_id=`, `PATCH /projects/{id}`, `DELETE /projects/{id}` |
| Tarefas | `POST /tasks`, `GET /tasks?project_id=`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}` |

### Regras de acesso verificadas pelos testes

- Quem não pertence à organização não acessa projetos nem tarefas dela.
- `viewer` apenas lê: não cria nem edita tarefas.
- `member` cria e edita tarefas, mas não as exclui.
- `admin` exclui tarefas.
- Excluir uma organização não é permitido a `admin`, `member` nem `viewer`.
- Atualizar uma organização não é permitido a `member` nem `viewer`.
- Uma tarefa só pode ser atribuída a quem pertence à organização do projeto.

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
| `SECRET_KEY` | obrigatória | Chave de assinatura do JWT. Mínimo de 32 caracteres. Use um valor forte e único. |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis para tokens, rate limit e Celery |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Validade do access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Validade do refresh token |
| `ALLOWED_ORIGINS` | localhost 3000 e 5173 | Origens CORS permitidas (lista separada por vírgula ou JSON). Em produção, deve conter a URL exata do frontend |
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

No Render, o start command executa `alembic upgrade head` antes de iniciar a API, então as migrations são aplicadas a cada deploy. O deploy é automático a cada merge no `main`, por isso as mudanças entram por branch e pull request, com o CI verde.

### Solução de problemas

- **Cadastro ou login falha no navegador, mas funciona no Swagger:** confira `ALLOWED_ORIGINS` no Render. Ele precisa conter a origem exata do frontend, sem barra final, por exemplo `https://teamhub-frontend-pi.vercel.app`.
- **Primeira requisição lenta:** é o cold start dos planos gratuitos do Render e do Neon.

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

Ao exceder, a API retorna `429 Too Many Requests` com `detail` em texto, em português, e o cabeçalho `Retry-After` com o tempo de espera em segundos.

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

Fluxo de contribuição: branch a partir do `main`, `pytest` verde localmente, pull request e merge somente com o CI verde.

## Testes

```bash
pytest -q
pytest --cov=app --cov-report=term-missing
```

Por domínio:

```bash
pytest tests/auth -q
pytest tests/organizations -q
pytest tests/projects -q
pytest tests/tasks -q
pytest tests/security -q
pytest tests/pagination -q
pytest tests/rate_limit -q
```

A suíte tem 126 testes e roda no GitHub Actions com Redis 7. Ela cobre autenticação, rotação de refresh token, RBAC, isolamento entre organizações (BOLA), paginação, rate limiting, auditoria e o contrato das mensagens de erro.

## Segurança

- Senhas protegidas com Argon2 e política mínima de força.
- JWT de curta duração; refresh token opaco, com hash no Redis, rotação atômica e revogação no logout.
- Controle de acesso por papel (RBAC) e checagem de pertencimento à organização em projetos e tarefas, com testes de acesso entre organizações.
- Validação de entrada e saída com Pydantic.
- Respostas 422 sem eco dos dados enviados (`input` omitido).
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
- As mensagens estão apenas em português, sem negociação de idioma (`Accept-Language`).

## Próximos passos

- Detecção de reutilização de refresh token.
- Internacionalização das mensagens com base em `Accept-Language`, se houver demanda.
- Worker do Celery em produção, se for necessário processamento assíncrono.

## Mudanças recentes

- Tradução para português de todas as mensagens de erro do backend (29 textos em 9 módulos).
- Handler global para erros de validação 422, com mensagens em português e sem eco do campo `input`.
- Testes atualizados para o novo contrato de mensagens.
- Correção do `ALLOWED_ORIGINS` no deploy para permitir o frontend em produção.
- Endpoints de memberships para convite e listagem de membros por organização.
- Padronização do `detail` dos erros 429 como texto, com o tempo de espera no cabeçalho `Retry-After`.
