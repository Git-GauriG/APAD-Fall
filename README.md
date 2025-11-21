# Auth Microservice for Githud (GitHard)
A standalone Flask microservice that provides **login** and **logout** endpoints for the Githud project, compatible with the existing monolith's MongoDB schema and the `utils/security.py` encryption (reverse + Caesar shift).

## Features
- `POST /auth/login` – verifies `userId` and `password` against `GitHard.users`, returns an opaque session token (stored in `GitHard.sessions` with TTL).
- `POST /auth/create_user` – creates a new user in `GitHard.users` with an encrypted password if the `userId` does not already exist.
- `POST /auth/logout` – invalidates a session token immediately.
- `GET /auth/validate` – validates a token and returns the associated `userId` if still active.
- `GET /health` (and `HEAD /health`) – liveness probe.
- **Stateless for clients**: clients just keep a bearer token; server uses a Mongo **sessions** collection with TTL index.
- **Compatible crypto**: uses the same reversible `encrypt/decrypt` as the monolith.

## Quickstart (local)
1. Create `.env` from the example:
   ```bash
   cp .env.example .env
   # fill in MONGO_USERNAME, MONGO_PASSWORD, MONGO_HOST, MONGO_DATABASE
   ```

2. Install & run:
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   flask --app app.py run -p 8081 --host 0.0.0.0
   ```

3. Smoke test:
   ```bash
   curl -s http://localhost:8081/health
   ```

## Docker
```bash
docker build -t githud-auth:latest .
docker run -p 8081:8081 --env-file .env githud-auth:latest
```

## Endpoints & cURL
### Login
```bash
curl -i -X POST 'http://localhost:8081/auth/login'   -H 'Content-Type: application/json'   -d '{"userId":"u123","password":"secret"}'
```
**200 OK**:
```json
{"token":"<opaque>","userId":"u123","expiresAt":"2025-12-01T12:34:56Z"}
```
**401** for wrong creds, **404** for unknown user.

### Validate
```bash
curl -i -X GET 'http://localhost:8081/auth/validate'   -H 'Authorization: Bearer <token>'
```
**200 OK**:
```json
{"valid":true,"userId":"u123"}
```

### Logout
```bash
curl -i -X POST 'http://localhost:8081/auth/logout'   -H 'Authorization: Bearer <token>'
```
**204 No Content** on success.

### Health
```bash
curl -I 'http://localhost:8081/health'
```

## Expected MongoDB
- Database: `GitHard`
- Collections:
  - `users` with documents like: `{ "userId": "u123", "password": "<encrypted>", "projects": [...] }`
  - `sessions` with TTL index on `expiresAt`

The service now also supports creating users via `POST /auth/create_user` while remaining compatible with existing monolith data.

