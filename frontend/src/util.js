export const fmt = (x, casas = 3) =>
  x === null || x === undefined ? "" : Number(x).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

export const COR = { solucao: "#B71C1C", conjunto: "#1E3A5F", demais: "#64748B" };

export const vazio = () => ({
  alternativas: ["A1", "A2"],
  criterios: ["Critério 1", "Critério 2"],
  tipos: ["beneficio", "custo"],
  matriz: [["", ""], ["", ""]],
  pesos: ["1", "1"],
});

// Dados da API (números) -> estado do formulário (texto)
export const paraFormulario = (p) => ({
  alternativas: [...p.alternativas],
  criterios: [...p.criterios],
  tipos: [...p.tipos],
  matriz: p.matriz.map((linha) => linha.map((x) => String(x))),
  pesos: p.pesos.map((x) => String(x)),
});

const numero = (texto, onde) => {
  const t = String(texto).trim().replace(",", ".");
  const n = t === "" ? NaN : Number(t);
  if (!Number.isFinite(n)) throw new Error(`Preencha ${onde} com um número (use ponto ou vírgula nos decimais).`);
  return n;
};

// Estado do formulário -> corpo da API. Lança Error com mensagem para o usuário.
export function paraApi(dados) {
  const nomes = (lista, rotulo) => {
    const limpos = lista.map((n) => n.trim());
    if (limpos.some((n) => n === "")) throw new Error(`Dê um nome a cada ${rotulo}.`);
    if (new Set(limpos).size !== limpos.length) throw new Error(`Os nomes de ${rotulo}s não podem se repetir.`);
    return limpos;
  };
  const alternativas = nomes(dados.alternativas, "alternativa");
  const criterios = nomes(dados.criterios, "critério");
  if (alternativas.length < 2) throw new Error("Informe ao menos 2 alternativas.");
  const matriz = dados.matriz.map((linha, i) =>
    linha.map((x, j) => numero(x, `o valor de "${criterios[i]}" para "${alternativas[j]}"`)));
  const pesos = dados.pesos.map((x, i) => {
    const n = numero(x, `o peso de "${criterios[i]}"`);
    if (n < 0) throw new Error(`O peso de "${criterios[i]}" não pode ser negativo.`);
    return n;
  });
  if (pesos.reduce((a, b) => a + b, 0) <= 0) throw new Error("A soma dos pesos precisa ser maior que zero.");
  return { matriz, tipos: dados.tipos, pesos, alternativas, criterios };
}

export function baixar(blob, nome) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nome;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const MODELO_CSV =
  "criterio;tipo;peso;Carro A;Carro B;Carro C\nPreço (mil reais);custo;2;30;20;25\nConforto (nota);beneficio;1;7;5;9\n";

// Dados do formulário -> CSV no mesmo formato aceito pela importação (separador ";", vírgula decimal)
export function dadosParaCsv(dados) {
  const campo = (t) => {
    const x = String(t).trim();
    return /[;"\n]/.test(x) ? `"${x.replace(/"/g, '""')}"` : x;
  };
  const num = (t) => String(t).trim().replace(".", ",");
  const linhas = [["criterio", "tipo", "peso", ...dados.alternativas.map(campo)].join(";")];
  dados.criterios.forEach((c, i) => {
    linhas.push([campo(c), dados.tipos[i], num(dados.pesos[i]), ...dados.matriz[i].map(num)].join(";"));
  });
  return linhas.join("\r\n") + "\r\n";
}

export const estiloAlternativa = (resultado, nome) => {
  if (resultado.solucao[0] === nome) return COR.solucao;
  if (resultado.solucao.includes(nome)) return COR.conjunto;
  return COR.demais;
};
