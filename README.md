# TeamHub SaaS

TeamHub é uma plataforma full-stack para gestão colaborativa de equipes, organizações, projetos e tarefas. O backend é uma API REST construída com FastAPI, e o frontend é uma aplicação React com TypeScript.

## Demonstração online

- **Frontend:** https://teamhub-frontend-pi.vercel.app
- **API:** https://teamhub-saas.onrender.com
- **Documentação interativa (Swagger):** https://teamhub-saas.onrender.com/docs
- **Health check:** https://teamhub-saas.onrender.com/health

> A aplicação está hospedada em serviços gratuitos. A primeira requisição após um período de inatividade pode levar alguns segundos, pois a instância do Render precisa ser iniciada.

## Como testar

1. Acesse o frontend em produção.
2. Crie uma conta na tela de registro.
3. Faça login.
4. Crie uma organização, um projeto e uma tarefa.
5. Você também pode testar a API diretamente pelo Swagger.

Use apenas dados fictícios e uma senha exclusiva para testes.

## Stack

| Categoria | Tecnologias |
|---|---|
| Backend | Python, FastAPI, Starlette, Uvicorn |
| Banco de dados e ORM | SQLModel, SQLAlchemy 2, Alembic, SQLite, PostgreSQL |
| Validação e configuração | Pydantic, Pydantic Settings |
| Segurança | JWT, OAuth2 Password Form, python-jose, passlib, argon2-cffi |
| Filas e limitação | Redis, Celery |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Shadcn UI |
| Testes | Pytest, pytest-cov, httpx |
| Infraestrutura | Docker, Docker Compose, Render, Vercel, GitHub Actions |

## Sobre o projeto

O TeamHub SaaS API é um projeto de backend para cenários de colaboração entre equipes e gestão de trabalho em ambientes organizacionais.

A aplicação é organizada em módulos de domínio e infraestrutura, separando rotas, schemas, models e componentes centrais de configuração, segurança, banco de dados, Redis, rate limiting e auditoria. Essa organização torna o código mais fácil de manter e testar.

## Funcionalidades

- Cadastro de usuários.
- Login com autenticação JWT.
- Refresh token com rotação.
- Logout com revogação do refresh token.
- Proteção de senhas com hash seguro.
- Organizações e memberships entre usuários e organizações.
- Gestão de projetos.
- Gestão de tarefas.
- Paginação em listagens de organizações, projetos e tarefas.
- Rate limiting com Redis em endpoints sensíveis.
- Processamento assíncrono de eventos de auditoria com Celery e Redis.
- Migrations versionadas com Alembic.
- Configuração por variáveis de ambiente.
- Documentação automática da API com Swagger e ReDoc.
- Frontend React para autenticação e gestão de tarefas.

## Arquitetura

O backend utiliza uma estrutura modular, com responsabilidades organizadas por camada:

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
│   └── security.py
├── models/
│   ├── membership.py
│   ├── organization.py
│   ├── project.py
│   ├── task.py
│   └── user.py
├── routes/
│   ├── auth.py
│   ├── memberships.py
│   ├── organizations.py
│   ├── projects.py
│   └── tasks.py
└── schemas/
    ├── auth.py
    ├── membership.py
    ├── organization.py
    ├── project.py
    ├── task.py
    └── user.py

migrations/
├── env.py
├── script.py.mako
└── versions/

tests/
├── auth/
├── memberships/
├── organizations/
├── pagination/
├── projects/
├── rate_limit/
├── tasks/
├── conftest.py
├── factories.py
├── markers.py
└── test_health.py
```

## Decisões de projeto

- Separação entre schemas da API e models de persistência.
- JWT de curta duração para autenticação de rotas protegidas.
- Refresh token opaco com rotação e revogação no Redis.
- Redis para rate limiting, refresh tokens e broker do Celery.
- Celery para processamento assíncrono de eventos de auditoria.
- Alembic para controle de versões do banco de dados.
- Testes separados por domínio funcional.
- Integração contínua com GitHub Actions.

## Como executar localmente

### Pré-requisitos

- Python 3.10 ou superior.
- Redis em execução.
- PostgreSQL para ambiente de produção ou SQLite para desenvolvimento.
- Docker e Docker Compose são opcionais.

### 1. Clonar o repositório

```bash
git clone [https://github.com/HighOffGrid/TeamHub-Saas.git](https://github.com/HighOffGrid/TeamHub-Saas.git)
cd TeamHub-Saas
```

### 2. Criar e ativar ambiente virtual

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS**

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

### 4. Criar o arquivo de ambiente

Crie um arquivo chamado `.env` na raiz do projeto:

```env
PROJECT_NAME=TeamHub SaaS
VERSION=1.0.0
SECRET_KEY=troque-por-uma-chave-forte
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
DATABASE_URL=sqlite:///./app.db
REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_ENABLED=true
RATE_LIMIT_FAIL_OPEN=true
TRUST_PROXY_HEADERS=false
```

O arquivo `.env` deve permanecer apenas na sua máquina e nunca deve ser enviado para o GitHub.

### 5. Aplicar migrations

```bash
alembic upgrade head
```

### 6. Iniciar a aplicação

```bash
uvicorn app.main:app --reload
```

### 7. Iniciar o worker do Celery

Em outro terminal, execute:

```bash
celery -A app.core.celery_app worker --loglevel=info
```

A API ficará disponível em:

- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Docker

O repositório inclui `docker-compose.yml` para facilitar a execução de serviços dependentes, como banco de dados, Redis e worker do Celery.

```bash
docker compose up --build
```

Para encerrar os serviços:

```bash
docker compose down
```

## Autenticação

O projeto usa OAuth2 Password Form para login, JWT bearer token de curta duração para acesso à API e refresh token opaco com rotação.

### Registro

```http
POST /api/v1/auth/register
Content-Type: application/json
```

```json
{
  "name": "Test User",
  "email": "user@example.com",
  "password": "12345678"
}
```

### Login

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded
```

```text
username=user@example.com&password=12345678
```

### Resposta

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
{
  "refresh_token": "<opaque-refresh-token>"
}
```

A rotação invalida o refresh token anterior e retorna um novo par de tokens.

### Logout

```http
POST /api/v1/auth/logout
Content-Type: application/json
```

```json
{
  "refresh_token": "<opaque-refresh-token>"
}
```

O logout revoga o refresh token informado.

### Rotas protegidas

Envie o access token no cabeçalho:

```http
Authorization: Bearer <jwt>
```

A documentação completa dos endpoints está disponível no Swagger em `/docs`.

## Paginação

As listagens de organizações, projetos e tarefas aceitam `limit` e `offset`.

```http
GET /api/v1/organizations?limit=20&offset=0
GET /api/v1/projects?organization_id=<id>&limit=20&offset=0
GET /api/v1/tasks?project_id=<id>&limit=20&offset=0
```

## Rate limiting

Os endpoints de registro e login possuem limite por IP:

- `POST /api/v1/auth/register`: 3 requisições por 60 segundos.
- `POST /api/v1/auth/login`: 5 requisições por 60 segundos.

Quando o limite é excedido, a API retorna `429 Too Many Requests`.

A variável `TRUST_PROXY_HEADERS` controla se a API confia no cabeçalho `X-Forwarded-For`. Em desenvolvimento, mantenha `false`. Em produção, habilite apenas se a API estiver atrás de um proxy confiável.

## Migrations

O projeto usa Alembic para versionamento do schema do banco de dados.

```bash
alembic revision --autogenerate -m "descricao_da_migration"
alembic upgrade head
alembic downgrade -1
```

## Testes

Executar a suíte completa:

```bash
pytest -q
```

Executar testes com relatório de cobertura:

```bash
pytest --cov=app --cov-report=term-missing
```

Executar testes por domínio:

```bash
pytest tests/auth -q
pytest tests/pagination -q
pytest tests/rate_limit -q
pytest tests/projects -q
pytest tests/tasks -q
```

## Segurança

- Senhas protegidas por hash seguro.
- Autenticação com JWT em rotas protegidas.
- Refresh token opaco com rotação e revogação.
- Logout com revogação de refresh token.
- Validação de dados de entrada e saída com Pydantic.
- Rate limiting com Redis para reduzir abuso em endpoints sensíveis.
- Variáveis de ambiente para configurações e segredos.
- Eventos de auditoria processados de forma assíncrona com Celery.
- Arquivos de log gerados localmente não são versionados.

## Próximos passos

- Revisar os endpoints com base no OWASP API Security Top 10.
- Implementar worker do Celery em produção.
- Melhorar a experiência do frontend com filtros, status e detalhes das tarefas.
- Adicionar refresh token no frontend.