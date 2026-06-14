# Public Demo Setup

This setup exposes the app through one public URL:

- `/` -> Next.js frontend on `localhost:3000`
- `/api/*` -> Spring Boot backend on `localhost:8080`
- `/ai/*` -> FastAPI BEAI service on `localhost:8000`

## Recommended Demo Path

Use a tunnel instead of opening your home router:

```powershell
cloudflared tunnel --url http://localhost:80
```

or:

```powershell
ngrok http 80
```

Share the generated HTTPS URL for the demo.

## Start Local Services

1. Start Qdrant, PostgreSQL, Ollama as usual.
2. Optionally start the app windows with:

```powershell
.\deploy\scripts\start-local-demo.ps1
```

Or start each service manually.

3. Start BEAI:

```powershell
cd BEAI
.\.venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

4. Start backend:

```powershell
cd BE
.\gradlew.bat bootRun
```

5. Start frontend for demo behind Nginx:

```powershell
cd FE
Copy-Item ..\deploy\env\fe.demo.env .env.local -Force
npm run dev
```

6. Start Nginx with `deploy/nginx/dqas-demo.conf`.

For Windows Nginx, copy `deploy/nginx/dqas-demo.conf` over your Nginx `conf/nginx.conf`, then run:

```powershell
nginx.exe -t
nginx.exe
```

Reload after config changes:

```powershell
nginx.exe -s reload
```

## Important

Do not build the frontend with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8080` for public demo. Remote browsers would call their own localhost and fail. Use:

```env
NEXT_PUBLIC_API_BASE_URL=
NEXT_PUBLIC_AI_API_BASE_URL=
```

The frontend already calls paths like `/api/auth/login` and `/ai/evaluations/retrieval`, so empty values mean same-origin requests through Nginx.

## Basic Checks

Open locally first:

```text
http://localhost/
http://localhost/api/auth/me
http://localhost/ai/health
```

Then open the public tunnel URL from another network.

## Cloudflare Named Tunnel

For a stable demo domain, copy `deploy/cloudflared/config.example.yml`, update `hostname` and `credentials-file`, then run:

```powershell
cloudflared tunnel run dqas-demo
```

## Shortcut Scripts

After BEAI, BE, and FE are running, start the public proxy/tunnel with:

```powershell
.\deploy\scripts\start-public-demo.ps1
```

Stop the public proxy/tunnel with:

```powershell
.\deploy\scripts\stop-public-demo.ps1
```
