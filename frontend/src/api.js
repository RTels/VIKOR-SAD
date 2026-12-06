// Cliente da API. Em produção o site e a API ficam na mesma origem; use VITE_API_URL se forem separados.
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function pedir(caminho, opcoes) {
  let resposta;
  try {
    resposta = await fetch(`${BASE}${caminho}`, opcoes);
  } catch {
    throw new Error("Não foi possível falar com o servidor. Verifique sua conexão e tente de novo.");
  }
  if (!resposta.ok) {
    let detalhe = `O servidor respondeu com erro ${resposta.status}.`;
    try {
      const corpo = await resposta.json();
      if (typeof corpo.detail === "string") detalhe = corpo.detail;
    } catch { /* corpo sem JSON */ }
    throw new Error(detalhe);
  }
  return resposta;
}

const json = (corpo) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(corpo),
});

export const api = {
  exemplos: async () => (await pedir("/api/exemplos")).json(),
  conferencia: async (exemplo, pesos) =>
    (await pedir(`/api/conferencia/${exemplo}${pesos ? `?pesos=${encodeURIComponent(pesos)}` : ""}`)).json(),
  resolver: async (corpo) => (await pedir("/api/resolver", json(corpo))).json(),
  sensibilidadeV: async (corpo) => (await pedir("/api/sensibilidade/v", json(corpo))).json(),
  sensibilidadePesos: async (corpo) => (await pedir("/api/sensibilidade/pesos", json(corpo))).json(),
  tradeoffs: async (corpo) => (await pedir("/api/tradeoffs", json(corpo))).json(),
  comparacao: async (corpo) => (await pedir("/api/comparacao", json(corpo))).json(),
  exportarCsv: async (corpo) => (await pedir("/api/exportar/csv", json(corpo))).blob(),
  importarCsv: async (arquivo) => {
    const form = new FormData();
    form.append("arquivo", arquivo);
    return (await pedir("/api/importar/csv", { method: "POST", body: form })).json();
  },
};
