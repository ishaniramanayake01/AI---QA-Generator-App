# QualiForge AI

AI-Powered Quality Engineering Platform

A project-independent AI platform for deep test case
generation, risk analysis, coverage assessment,
quality evaluation and test case improvement.

React + TypeScript + Vite + Tailwind CSS frontend, with the Python FastAPI V5.2.1 backend (V5.3 with the dedicated context and hidden-scenario stages removed). Includes 17 core API endpoints and two read-only dashboard endpoints. No paid Gemini subscription is required; free-tier quota and provider availability still apply. This is a local development application, not a secured multi-user production service.

## 1. Prerequisites
Windows PowerShell, Python 3.11 or 3.12, Node.js 22 LTS, npm, VS Code, and an authorized Gemini API key. Install from python.org, nodejs.org and code.visualstudio.com. Obtain the API key from https://aistudio.google.com/apikey. Only send company-approved data to Gemini. No Ollama required.

## 2. Extract and open
Extract the ZIP, open the QA_Studio directory in VS Code. Keep your old project as a backup. The new application has two independent folders: backend and frontend.

## 3. Backend setup (terminal 1)
Run from QA_Studio:
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Open backend/.env. Set GEMINI_API_KEY to your own key and GEMINI_MODEL to a model ID available to your Google AI Studio project. All other settings can remain at the provided conservative defaults. Do not commit .env. Existing keys can be reused if authorized. The defaults do not increase Google's quotas and the local request budget is not an authoritative Google usage counter.

Optional validation:
```powershell
.\.venv\Scripts\python.exe -m unittest -v test_core
```
Start the backend:
```powershell
.\.venv\Scripts\python.exe -m uvicorn studio:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs and execute GET /health. Version should be 5.2.1. A configured key is not proof of a working API connection.

## 4. Frontend setup (terminal 2)
Open a second terminal from QA_Studio:
```powershell
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173. Keep both terminals running. The Vite proxy sends /api requests to FastAPI on port 8000; no CORS changes needed. If npm.ps1 execution is blocked, use npm.cmd install and npm.cmd run dev.

## 5. Use the application
1. Select Projects or Workflow. Upload a requirements document or existing Excel test cases (XLSX, CSV, text-based PDF, DOCX, TXT; max 5 MB). Optional requirements and bug reports can be attached before processing.
2. The backend creates the project ID automatically. Select saved projects from the list or paste a previous ID if it exists in this backend's storage.
3. Choose Individual or Automatic mode on Workflow.
4. Automatic: click Generate complete / Resume. Check the response; incomplete is not success even if HTTP status is 200.
5. Individual: run requirement analysis, optional bug analysis, risk analysis, generation, duplicate removal, initial coverage, initial evaluation, missing scenario detection, improvement, final duplicate removal, final coverage, final evaluation. Do not rerun earlier stages unnecessarily because they can invalidate later results.
6. Test cases page: filter by module, search, and expand a case to see the stored fields. Dashboard shows actual saved counts and quality scores; no fabricated data. The dashboard displays reported gaps.
7. Reports: download test cases, quality evaluation and coverage Excel files. Intermediate reports are available when corresponding outputs exist. Final assessment requires improved cases and fresh coverage/evaluation.

## 6. Reuse an old project
Stop the old backend first. Back up its storage folder, then copy its storage/v5_projects contents into the new backend/storage/v5_projects folder. Do not overwrite unrelated existing projects. Paste the old ID in Projects. Compatibility depends on the saved schema; older results may require recalculation. Never run two servers writing the same storage. The old HTML frontend is not needed.

## 7. Troubleshooting
- Backend unavailable: verify port 8000 and terminal logs; use studio:app rather than main:app to expose dashboard endpoints.
- 409: run required preceding stage.
- 429: quota exceeded; resume after quota is available. Do not repeatedly upload or retry.
- 502/503: inspect backend error; test Gemini separately and resume once the issue resolves.
- 200 incomplete: inspect failed_stage and error, then resume with same project ID.
- Port already in use: stop old server or adjust both Vite proxy and backend consistently.
- Frontend build: npm run build; npm run preview serves the built UI with the same local API proxy.

## 8. Limitations and security
The core AI engine retains batch processing, missing scenario detection and checkpoint recovery. The three dedicated discovery endpoints and their UI controls are removed. Previously saved test cases (including any already merged additions) are preserved when migrating old projects. Dashboard polls committed saved outputs every 2.5 seconds during a request; it does not expose exact live batch counts or provider quota. Individual stages marked 'Ran this session' are action history, not a proof of freshness. Saved coverage may refer to initial or final assessment. No authentication, cancellation, concurrent multi-user processing, or actual Playwright execution. Do not expose the backend or Vite server publicly. AI can miss scenarios and cannot verify actual bugs without test execution. Requirements inferred from existing cases are not confirmed requirements. No paid API access or Ollama is included. Custom React UI components and CSS/Tailwind are used instead of shadcn/ui; module charts use CSS rather than Recharts to reduce dependencies.

## 9. Daily startup
Terminal 1 in backend: `.\.venv\Scripts\python.exe -m uvicorn studio:app --host 127.0.0.1 --port 8000`
Terminal 2 in frontend: `npm run dev`
Open http://127.0.0.1:5173. Stop each server with Ctrl+C.

## 10. Validation status
Python syntax and mocked core workflow tests passed in the packaging environment. npm dependencies were unavailable in the offline cache, and google-genai was not installed, so a full frontend build and live Gemini integration are not verified. Run the commands above on your machine before sharing the project.
