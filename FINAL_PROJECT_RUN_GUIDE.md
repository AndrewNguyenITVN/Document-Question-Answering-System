# Running the final DQAS project

The runnable final project is split across two drives:

- Frontend: `C:\Users\Admin\Documents\LuanVan\Code\FE`
- Java backend: `C:\Users\Admin\Documents\LuanVan\Code\BE`
- Final AI service: `D:\BEAI_C3_QWEN3`

The AI deployment on drive D remains dependent on these locations on drive C:

- Existing text indexes and document storage: `C:\Users\Admin\Documents\LuanVan\Code\BEAI\storage`
- Qwen3-VL and ColPali model snapshots: `C:\Users\Admin\Documents\LuanVan\Code\.local-models`
- Shared Python packages: the virtual environments referenced by the `.pth` files in `D:\BEAI_C3_QWEN3`

## One-click startup

Double-click:

```text
C:\Users\Admin\Documents\LuanVan\Code\START_FINAL_PROJECT.cmd
```

The launcher performs the following operations:

1. Checks the FE, BE and final BEAI source paths and required model directories.
2. Starts Docker Desktop when needed.
3. Starts or creates PostgreSQL on port 5432 and Qdrant on port 6333 with persistent Docker volumes.
4. Starts Ollama and verifies that `qwen3.5:9b` is installed.
5. Starts BEAI on port 8000, Java BE on port 8080 and FE on port 3000.
6. Waits for all three application services to respond before reporting success.

Runtime logs are written to:

```text
C:\Users\Admin\Documents\LuanVan\Code\.final-runtime\logs
```

The application is available at `http://localhost:3000`. Swagger UI is available at
`http://localhost:8080/swagger-ui.html`, and BEAI health can be checked at
`http://localhost:8000/ai/health`.

To stop the application and its PostgreSQL and Qdrant containers, double-click:

```text
C:\Users\Admin\Documents\LuanVan\Code\STOP_FINAL_PROJECT.cmd
```

## Manual startup

Use separate PowerShell windows in this order after PostgreSQL, Qdrant and Ollama are running.

Final BEAI:

```powershell
Set-Location 'D:\BEAI_C3_QWEN3'
powershell.exe -ExecutionPolicy Bypass -File '.\start.ps1'
```

Java backend:

```powershell
Set-Location 'C:\Users\Admin\Documents\LuanVan\Code\BE'
.\gradlew.bat bootRun
```

Frontend:

```powershell
Set-Location 'C:\Users\Admin\Documents\LuanVan\Code\FE'
npm.cmd run dev
```

Use `npm.cmd` instead of `npm` because the current PowerShell execution policy blocks `npm.ps1`.

## Configuration used by the three services

| Component | Address | Connection |
|---|---|---|
| FE | `http://localhost:3000` | Calls Java at port 8080 and BEAI at port 8000 |
| BE | `http://localhost:8080` | Calls BEAI through `AI_SERVICE_BASE_URL=http://localhost:8000` |
| BEAI | `http://localhost:8000` | Uses Qdrant at port 6333 and Ollama at port 11434 |
| PostgreSQL | `localhost:5432` | Database `dqas`, user `postgres` |
| Qdrant | `http://localhost:6333` | Collection `dqas_text_chunks` |
| Ollama | `http://localhost:11434` | Generator model `qwen3.5:9b` |

