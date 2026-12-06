import { describe, expect, it } from "vitest";
import { dadosParaCsv, estiloAlternativa, fmt, paraApi, paraFormulario, vazio } from "./util.js";

const dados = (extra = {}) => ({
  alternativas: ["A1", "A2"], criterios: ["Preço", "Conforto"], tipos: ["custo", "beneficio"],
  matriz: [["30", "20"], ["7", "5"]], pesos: ["2", "1"], ...extra,
});

describe("paraApi", () => {
  it("converte texto em números, aceitando vírgula decimal", () => {
    const corpo = paraApi(dados({ matriz: [["30,5", "20"], ["7", "5.5"]], pesos: ["0,5", "1"] }));
    expect(corpo.matriz).toEqual([[30.5, 20], [7, 5.5]]);
    expect(corpo.pesos).toEqual([0.5, 1]);
    expect(corpo.tipos).toEqual(["custo", "beneficio"]);
  });
  it("diz qual célula está vazia", () => {
    expect(() => paraApi(dados({ matriz: [["30", ""], ["7", "5"]] }))).toThrow(/"Preço" para "A2"/);
  });
  it("recusa nomes vazios ou repetidos e menos de 2 alternativas", () => {
    expect(() => paraApi(dados({ alternativas: ["A1", " "] }))).toThrow(/nome a cada alternativa/);
    expect(() => paraApi(dados({ criterios: ["X", "X"] }))).toThrow(/não podem se repetir/);
    expect(() => paraApi({ ...dados(), alternativas: ["A1"], matriz: [["1"], ["2"]] })).toThrow(/ao menos 2 alternativas/);
  });
  it("recusa pesos negativos ou soma zero", () => {
    expect(() => paraApi(dados({ pesos: ["-1", "1"] }))).toThrow(/não pode ser negativo/);
    expect(() => paraApi(dados({ pesos: ["0", "0"] }))).toThrow(/maior que zero/);
  });
  it("o formulário vazio não passa sem preenchimento", () => {
    expect(() => paraApi(vazio())).toThrow(/Preencha/);
  });
});

describe("utilitários", () => {
  it("fmt usa vírgula decimal", () => expect(fmt(0.4654, 4)).toBe("0,4654"));
  it("paraFormulario faz ida e volta com paraApi", () => {
    const p = { alternativas: ["A", "B"], criterios: ["c"], tipos: ["custo"], matriz: [[1.5, 2]], pesos: [1] };
    expect(paraApi(paraFormulario(p))).toEqual(p);
  });
  it("estiloAlternativa distingue solução, conjunto e demais", () => {
    const r = { solucao: ["A3", "A5"] };
    expect(estiloAlternativa(r, "A3")).toBe("#B71C1C");
    expect(estiloAlternativa(r, "A5")).toBe("#1E3A5F");
    expect(estiloAlternativa(r, "A1")).toBe("#64748B");
  });
});

describe("dadosParaCsv", () => {
  it("gera o formato da importação, com vírgula decimal", () => {
    const csv = dadosParaCsv(dados({ matriz: [["30.5", "20"], ["7", "5"]] }));
    expect(csv).toBe("criterio;tipo;peso;A1;A2\r\nPreço;custo;2;30,5;20\r\nConforto;beneficio;1;7;5\r\n");
  });
});
