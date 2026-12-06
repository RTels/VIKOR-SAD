# vikor-sad

A decision support system (DSS) for multi-criteria decision making based on the **VIKOR** method. It ranks a finite set of alternatives under conflicting criteria with different units, proposes a **compromise solution**, and tells you when that solution is not unique.

On top of the method itself it provides sensitivity analysis (to the parameter `v` and to each criterion weight), implicit trade-offs, comparison with TOPSIS, PROMETHEE and ELECTRE II, a guided interactive mode, a Markdown report, and charts. The core is pure Python with no runtime dependencies.

> Built by two students for the Decision Support Systems course (SAD) at the Centro de Informática, UFPE. This README is in English; the command-line interface, its messages, the charts, the code identifiers and the notes in `docs/` are in Brazilian Portuguese.
>
> **Authors:** Rafael Teles and Diego Rafael

## Why it is more than a formula

VIKOR returns more than a winner. It checks two conditions on the best-ranked alternative:

- **C1, acceptable advantage:** `Q(A2) - Q(A1) >= DQ`, with `DQ = 1/(J-1)` by default.
- **C2, acceptable stability:** `A1` is also best in `S` or in `R`.

If both hold, the solution is unique. Otherwise the system returns a **compromise set** and says why. In the Drina hydropower case from the literature, with weights favouring social criteria, the answer is `{A5, A3, A6}` rather than a single option, because the advantage condition fails.

![Q by weight set](docs/img/drina_conjuntos_de_pesos.png)

## Quick start

```bash
pip install .            # core only; Python 3.9+
pip install ".[viz]"     # adds matplotlib for charts
```

Run a case from the `data/` folder:

```bash
vikor-sad rodar data/drina_hidreletricas.json --pesos W3
```

```
Caso: drina_hidreletricas | 6 alternativas, 8 critérios | pesos: W3 | v = 0,50

Conjunto de compromisso: A5, A3, A6. Não há uma única vencedora.
Motivo: C1 não foi atendida. A vantagem de A5 sobre A3 é pequena demais; ...

Condições:
  C1, vantagem aceitável: NÃO atendida. Q da 2ª menos Q da 1ª = 0,106; mínimo DQ = 0,200.
  C2, estabilidade: atendida. A5 é a melhor em R, mas não em S.

Posição  Alternativa  Q      S      R      No conjunto
1        A5           0,041  0,243  0,044  sim
2        A3           0,147  0,193  0,080  sim
3        A6           0,191  0,232  0,083  sim
...
```

Without installing, run from the repository root with `PYTHONPATH=src python -m vikor_sad ...`.

## Commands

| Command | What it does |
|---|---|
| `rodar CASE` | Computes `S`, `R`, `Q`, checks C1 and C2, prints the compromise solution. |
| `sensibilidade CASE --tipo v` | Splits `v` in [0, 1] into ranges with the same result and prints the **exact** breakpoints. |
| `sensibilidade CASE --tipo pesos` | Range in which each weight can vary, one at a time, before the result changes (`--modo conjunto` or `lider`). |
| `tradeoffs CASE --criterio NAME` | Implicit trade-offs between criteria; with `--tr` derives new weights from trade-offs you choose. |
| `benchmarks CASE` | Compares with TOPSIS (vector and linear normalisation), PROMETHEE and ELECTRE II, and checks the algebraic identities. |
| `interativo CASE` | Guided loop: see the result, correct trade-offs, recompute weights, repeat. Every round is saved as a scenario. |
| `relatorio CASE` | Writes a full Markdown report. |
| `graficos CASE --pasta DIR` | Writes three PNG charts (needs matplotlib). |

Common options: `--pesos NAME`, `--v`, `--dq`, `--c2 S_ou_R|S_e_R`, `--sem-normalizar`. Use `vikor-sad --ajuda` for the full list. Errors always say what happened and what to do, exit with code 2, and never print a traceback. Nothing is overwritten unless you pass `--sobrescrever`.

## Input formats

**JSON** (see `data/`): `alternativas`, `criterios`, `tipos` (`beneficio` or `custo`), `matriz` (one row per criterion) and `pesos` (a list, or several named sets).

**CSV**: one row per criterion, columns `criterio, tipo, peso, <alternative 1>, <alternative 2>, ...`. Accepts `,` or `;` as separator (with `;`, decimal commas as in Excel) and accented or plain type names.

```csv
criterio;tipo;peso;A;B;C
Preço;custo;0,5;30;20;25
Conforto;benefício;0,5;7;5;9
```

## Python API

```python
from vikor_sad import Problema, vikor
from vikor_sad.sensitivity import segmentos_v, eventos_v

problema = Problema(
    matriz=[[1, 2, 5], [3000, 3750, 4500]],      # rows = criteria, columns = alternatives
    tipos=["custo", "beneficio"],
    pesos=[0.5, 0.5],
    alternativas=["A1", "A2", "A3"],
    criterios=["Risco", "Altitude"],
)
r = vikor(problema, v=0.5)
print(r.solucao, r.unica, r.c1, r.c2)             # ('A2',) True True True

for e in eventos_v(segmentos_v(problema)):         # exact breakpoints in v
    print(e["v"], e["lider_mudou"])
```

`vikor()` is `vikor(problema, v=0.5, dq=None, c2="S_ou_R", tol=1e-9, normalizar_pesos=True, ideal_fixo=None)`. `ideal_fixo=(f_star, f_minus)` replaces the best and worst values taken from the alternative set, which removes the method's dependence on that set.

## Sensitivity to v, exactly

`Q` is linear in `v`, so the breakpoints are computed in closed form instead of scanning a grid. In the Drina case with socially weighted criteria (W4), the leader changes from A5 to A3 at `v = 0.4654`:

![Q as a function of v](docs/img/drina_w4_q_v.png)

## Validation

The test suite has **181 passing tests** (plus 3 expected failures that pin known divergences). It reproduces published results from two journal articles, using values typed from the page images and compared to the last printed decimal:

- the mountain climber example (S, R, Q, TOPSIS with vector and linear normalisation, weight-stability intervals);
- the Drina hydropower case for five weight sets (S, R, Q, compromise sets, weight-stability intervals, trade-offs, PROMETHEE flows, ELECTRE II indices, TOPSIS indices);
- invariance to positive linear changes of unit, sign conventions and edge cases (two alternatives, ties, constant criteria, zero weights);
- the identities `Phi_j = -J*S_j + c` (PROMETHEE) and `d*_j = R_j / max(w)` (ELECTRE II).

Where the implementation disagrees with a printed value, the test says so instead of hiding it. The documented divergences are in [`docs/notas_metodologicas.md`](docs/notas_metodologicas.md) and include a weight-stability interval that does not reproduce with the algorithm as printed, small deviations in one weight set, and six table entries that the article truncates instead of rounding.

```bash
pip install -e ".[dev,viz]"
pytest
```

## Design

| Module | Role |
|---|---|
| `models.py` | Immutable `Problema` (validated input) and `Resultado`. |
| `core.py` | VIKOR. Standard library only. |
| `sensitivity.py` | Exact breakpoints in `v`, weight stability, trade-offs. |
| `benchmarks.py` | TOPSIS, PROMETHEE (linear), ELECTRE II. |
| `io.py` | JSON and CSV input, safe output, friendly errors. |
| `relatorio.py` | All user-facing text, as plain text or Markdown. |
| `cli.py` | Argument parsing and the interactive mode. |
| `viz.py` | Charts; matplotlib is optional. |

The computation modules do not import the CLI or plotting code. Convention throughout: **lower is better** in `S`, `R` and `Q`. Choices the source articles leave open are explicit parameters and are listed in the notes: the rule when C1 and C2 both fail, `dq`, the C2 definition, and which "stability" definition to use for weights.

```
vikor-sad/
├── src/vikor_sad/      core, sensitivity, benchmarks, io, relatorio, cli, viz
├── tests/              181 tests against published results
├── data/               two cases, plus the published reference values used by the tests
└── docs/               methodological notes, literature context, README images
```

## Limitations

- The result depends on the set of alternatives, because the best and worst values come from it. Adding or removing an alternative can change the ranking; `ideal_fixo` avoids this at the cost of defining an ideal.
- VIKOR assumes a linear relation between each criterion and the decision maker's utility, and aggregating non-commensurable criteria calls for care.
- Weight stability is defined for one weight at a time.
- Fuzzy and group-decision variants are out of scope (see [`docs/contexto_literatura.md`](docs/contexto_literatura.md)).

## References

- Opricovic, S.; Tzeng, G.-H. (2004). Compromise solution by MCDM methods: a comparative analysis of VIKOR and TOPSIS. *European Journal of Operational Research* 156(2), 445–455.
- Opricovic, S.; Tzeng, G.-H. (2007). Extended VIKOR method in comparison with outranking methods. *European Journal of Operational Research* 178(2), 514–529.
- Mardani, A.; Zavadskas, E. K.; Govindan, K.; Senin, A. A.; Jusoh, A. (2016). VIKOR technique: a systematic review of the state of the art literature on methodologies and applications. *Sustainability* 8(1), 37.

The articles are not included in this repository.
