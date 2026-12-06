"""Post-deploy check: python scripts/smoke.py https://your-app.example

Calls the public API and verifies the Drina case (weights W1) gives A5.
Standard library only. Exit code 0 = all good.
"""
import json
import sys
import time
import urllib.request


def chamar(base, caminho, corpo=None):
    dados = None if corpo is None else json.dumps(corpo).encode()
    req = urllib.request.Request(base + caminho, data=dados, headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r), time.time() - t0


def main(base):
    base = base.rstrip("/")
    falhas = []

    def verificar(nome, ok, extra=""):
        print(("OK   " if ok else "FALHA"), nome, extra)
        if not ok:
            falhas.append(nome)

    with urllib.request.urlopen(base + "/", timeout=90) as r:
        verificar("site (GET /)", r.status == 200 and b"<div id=\"root\"" in r.read())
    saude, t = chamar(base, "/api/saude")
    verificar("GET /api/saude", bool(saude), f"{t:.1f}s")
    exemplos, _ = chamar(base, "/api/exemplos")
    drina = next(e for e in exemplos if e["id"] == "drina")
    problema = dict(drina["problema"], pesos=drina["conjuntos_de_pesos"]["W1"])
    corpo = {"problema": problema}
    r, t = chamar(base, "/api/resolver", corpo)
    verificar("POST /api/resolver: W1 -> A5", r["solucao"] == ["A5"], f"{t:.1f}s")
    r, t = chamar(base, "/api/sensibilidade/v", corpo)
    verificar("POST /api/sensibilidade/v", bool(r), f"{t:.1f}s")
    r, t = chamar(base, "/api/sensibilidade/pesos", corpo)
    verificar("POST /api/sensibilidade/pesos (the slowest)", bool(r), f"{t:.1f}s")
    r, t = chamar(base, "/api/comparacao", corpo)
    verificar("POST /api/comparacao", bool(r), f"{t:.1f}s")
    print("\n" + ("ALL GOOD" if not falhas else "FAILED: " + ", ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
