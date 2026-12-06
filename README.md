# vikor-sad

A web decision support system (DSS) for multi-criteria decision making based on the **VIKOR** method. You enter alternatives and criteria (or import a CSV), and the system ranks the alternatives, proposes a **compromise solution**, and tells you when that solution is not unique. It reproduces the results published in the original articles and extends them with sensitivity analysis, implicit trade-offs and comparison with other methods.

> Built by two students for the Decision Support Systems course (SAD) at the Centro de Informática, UFPE. The web interface, the command-line interface, its messages and the notes in `docs/` are in Brazilian Portuguese; this README is in English.
>
> **Authors:** Rafael Teles and Diego Rafael

**Live demo:** https://vikor-sad-amzf.vercel.app (hosted on Vercel's free plan; see [Deployment](#deployment))

**Base article:** Opricovic, S.; Tzeng, G.-H. (2007). *Extended VIKOR method in comparison with outranking methods.* European Journal of Operational Research 178(2), 514–529. [doi:10.1016/j.ejor.2006.01.020](https://doi.org/10.1016/j.ejor.2006.01.020)

![Result screen](docs/img/w_resultado.png)

## What it does

VIKOR returns more than a winner. It checks two conditions on the best-ranked alternative:

- **C1, acceptable advantage:** `Q(A2) - Q(A1) >= DQ`, with `DQ = 1/(J-1)` by default.
- **C2, acceptable stability:** `A1` is also best in `S` or in `R`.

If both hold, the solution is unique. Otherwise the system returns a **compromise set** and explains why. In the Drina hydropower case from the article, with weights favouring social criteria, the answer is `{A3, A5, A6}` instead of one option, because the advantage condition fails.

The web app is written for people who do not know the method:

- **Data entry:** an editable table of alternatives and criteria, with a "higher is better / lower is better" choice per criterion, **CSV import** (with a downloadable template, and a button to download your own data in the same format) and ready-made examples from the articles.
- **Result in plain language:** the solution, the two conditions (with icons *and* words), a ranking table, and charts of `Q` and of `S × R`.
- **"Check against the article":** for the example cases, compares every computed value with the published one and reports which match and which have a documented difference.
- **"What if something changes?":** sensitivity to the parameter `v` (exact breakpoints), sensitivity to each weight, implicit trade-offs (you can enter your own and recompute the weights), and comparison with TOPSIS, PROMETHEE and the ELECTRE II indices (the indices only, not the full ELECTRE II ranking).
- **Export:** results as CSV (Excel-friendly, `;` separator with decimal comma, or `,` with decimal point): the ranking plus a summary block with the solution, C1, C2, `v`, `DQ` and the margin `Q(A2) - Q(A1)`.
- Accessible by keyboard, with labelled fields, tab navigation with arrow keys, plain-text errors that say what to fix, a notice when the data changed since the last calculation, and a layout that works on a phone.

![Sensitivity to v](docs/img/w_analises_v.png)

## Architecture

```
vikor-sad/
├── backend/            Python: the VIKOR library, the FastAPI app, the CLI, the tests
│   ├── src/vikor_sad/  core, sensitivity, benchmarks, io, relatorio, cli, viz
│   ├── app/            FastAPI app (API under /api, optionally serves the built site)
│   ├── data/           the two example cases + the published reference values
│   └── tests/          211 tests
├── frontend/           React + Vite (charts with Recharts), 8 unit tests
├── api/index.py        serverless entry point (Vercel)
├── Dockerfile          one image: builds the site and serves site + API
└── docs/               methodological notes, literature context, images
```

The computation lives in a pure-Python library (`vikor_sad`, no runtime dependencies); the API is a thin layer on top of it, and the browser only draws what the API returns. The same library powers a command-line interface.

## Run locally

Requirements: Python 3.9+ and Node 18+.

```bash
# 1. API
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src:. uvicorn app.main:app --port 8000

# 2. Web app (development, in another terminal)
cd frontend
npm install
npm run dev          # http://localhost:5173, /api is proxied to port 8000
```

To serve everything from one port, build the site and point the API at it:

```bash
cd frontend && npm install && npm run build && cd ../backend
VIKOR_FRONTEND_DIST=../frontend/dist PYTHONPATH=src:. uvicorn app.main:app --port 8000
# open http://localhost:8000
```

Or with Docker:

```bash
docker build -t vikor-sad .
docker run -p 8000:8000 vikor-sad
```

## Deployment

The live demo runs on Vercel's free plan (Hobby). The Docker image is an alternative that was prepared but not deployed; check each platform's current free-plan terms before relying on it.

- **Vercel:** `vercel.json` builds the site as static files (`frontend/dist`) and `api/index.py` exposes the FastAPI app as a serverless function under `/api`. Import the repository in Vercel and deploy with the default settings. Functions have a time limit on the free plan; the weight-stability analysis takes about 4 seconds on the Drina case.
- **Docker (Hugging Face Spaces, Render, a university VM, ...):** the root `Dockerfile` builds the site and serves it together with the API on `$PORT` (default 8000). For a Hugging Face Space (SDK: Docker), run `deploy/publicar_hf.sh <space git url>`; it pushes the current commit with the Space header (`deploy/huggingface_README.md`). If the site and the API end up on different origins, set `VIKOR_CORS_ORIGINS` on the API (comma-separated origins) and `VITE_API_URL` when building the site.

After deploying, check the public URL (home page, API, and the slowest endpoint):

```bash
python scripts/smoke.py https://your-app.example
```

Continuous integration (`.github/workflows/ci.yml`) runs the backend and frontend tests and the site build on every push.

Environment variables: `VIKOR_CORS_ORIGINS` (allowed origins; defaults to the local dev server) and `VIKOR_FRONTEND_DIST` (folder of the built site; when set, the API also serves it).

## Using the web app

1. **Your data:** pick an example, import a CSV, or fill the table. For each criterion choose whether a higher or lower value is better and give it a weight.
2. **Calculate.** Read the headline (single solution or compromise set), the two conditions, the ranking and the charts. *Advanced options* let you change `v`, the minimum advantage `DQ` and the C2 rule.
3. **What if something changes?** Explore `v`, weights, trade-offs and other methods. For the example cases, use *Check against the article*.

**CSV format:** one row per criterion; columns `criterio, tipo, peso, <alternative 1>, <alternative 2>, ...`. Separator `,` or `;` (with `;`, decimal commas as in Excel); `tipo` is `beneficio` (higher is better) or `custo` (lower is better), with or without accents.

```csv
criterio;tipo;peso;Carro A;Carro B;Carro C
Preço (mil reais);custo;2;30;20;25
Conforto (nota);beneficio;1;7;5;9
```

## API

Interactive documentation is served by FastAPI at `/docs`.

| Endpoint | Purpose |
|---|---|
| `GET /api/saude` | Health check. |
| `GET /api/exemplos` | The example cases from the articles, with their weight sets. |
| `GET /api/conferencia/{exemplo}?pesos=W3` | Computed values next to the published ones. |
| `POST /api/resolver` | `S`, `R`, `Q`, C1, C2, compromise set, ranking and explanations. |
| `POST /api/sensibilidade/v` | Exact breakpoints in `v` and the lines of `Q(v)`. |
| `POST /api/sensibilidade/pesos` | Stability interval of each weight (`modo`: `conjunto` or `lider`). |
| `POST /api/tradeoffs` | Implicit trade-offs; with `tr`, new weights and the new result. |
| `POST /api/comparacao` | TOPSIS, PROMETHEE, ELECTRE II indices and the algebraic identities. |
| `POST /api/importar/csv` | Upload a CSV (max 1 MB) and get the problem as JSON. |
| `POST /api/exportar/csv` | The ranking and a summary of the conclusion as a CSV file. |

Errors come back as HTTP 422 with `{"detail": "<what happened and what to do>"}`, in Portuguese.

## Command-line interface

The library also ships a CLI (Portuguese): `vikor-sad rodar`, `sensibilidade`, `tradeoffs`, `benchmarks`, `relatorio`, `graficos` and a guided `interativo` mode.

```bash
cd backend && pip install ".[viz]"
vikor-sad rodar data/drina_hidreletricas.json --pesos W3
```

```
Caso: drina_hidreletricas | 6 alternativas, 8 critérios | pesos: W3 | v = 0,50

Conjunto de compromisso: A5, A3, A6. Não há uma única vencedora.
Motivo: C1 não foi atendida. ...
```

## Validation

The backend has **211 passing tests** (plus 3 expected failures that pin known divergences) and the frontend has 8. They reproduce published results from two journal articles, using values typed from the page images and compared to the last printed decimal:

- the mountain climber example (S, R, Q, TOPSIS with vector and linear normalisation, weight-stability intervals);
- the Drina hydropower case for five weight sets (S, R, Q, compromise sets, weight-stability intervals, trade-offs, PROMETHEE flows, ELECTRE II indices, TOPSIS indices);
- invariance to positive linear changes of unit, sign conventions and edge cases (two alternatives, ties, constant criteria, zero weights);
- the identities `Phi_j = -J*S_j + c` (PROMETHEE) and `d*_j = R_j / max(w)` (ELECTRE II);
- the API: responses, friendly errors, CSV import and export, CORS and static serving.

Where the implementation disagrees with a printed value, the tests say so instead of hiding it. The documented divergences are in [`docs/notas_metodologicas.md`](docs/notas_metodologicas.md): a weight-stability interval that does not reproduce with the algorithm as printed, small deviations in one weight set, and six table entries that the article truncates instead of rounding.

```bash
cd backend && pip install -r requirements.txt pytest httpx && pytest
cd frontend && npm test
```

## Limitations

- The result depends on the set of alternatives, because the best and worst values come from it. Adding or removing an alternative can change the ranking; the `ideal_fixo` option of the library avoids this at the cost of defining an ideal.
- VIKOR assumes a linear relation between each criterion and the decision maker's utility, and aggregating non-commensurable criteria calls for care.
- Weight stability is defined for one weight at a time.
- Fuzzy and group-decision variants are out of scope (see [`docs/contexto_literatura.md`](docs/contexto_literatura.md)).
- The app keeps no data on the server: nothing is saved between sessions.

## References

- Opricovic, S.; Tzeng, G.-H. (2004). Compromise solution by MCDM methods: a comparative analysis of VIKOR and TOPSIS. *European Journal of Operational Research* 156(2), 445–455. [doi:10.1016/S0377-2217(03)00020-1](https://doi.org/10.1016/S0377-2217(03)00020-1)
- Opricovic, S.; Tzeng, G.-H. (2007). Extended VIKOR method in comparison with outranking methods. *European Journal of Operational Research* 178(2), 514–529. [doi:10.1016/j.ejor.2006.01.020](https://doi.org/10.1016/j.ejor.2006.01.020)
- Mardani, A.; Zavadskas, E. K.; Govindan, K.; Senin, A. A.; Jusoh, A. (2016). VIKOR technique: a systematic review of the state of the art literature on methodologies and applications. *Sustainability* 8(1), 37. [doi:10.3390/su8010037](https://doi.org/10.3390/su8010037)

The articles are not included in this repository.
