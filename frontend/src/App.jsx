import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import Analises from "./Analises.jsx";
import { GLOSSARIO } from "./glossario.js";
import Resultado from "./Resultado.jsx";
import TabelaDados from "./TabelaDados.jsx";
import { MODELO_CSV, baixar, dadosParaCsv, paraApi, paraFormulario, vazio } from "./util.js";

const ARTIGO = "https://doi.org/10.1016/j.ejor.2006.01.020";

export default function App() {
  const [exemplos, setExemplos] = useState([]);
  const [dados, setDados] = useState(vazio());
  const [exemplo, setExemplo] = useState(null);          // { id, pesos } enquanto os dados são os do artigo
  const [v, setV] = useState(0.5);
  const [dq, setDq] = useState("");
  const [c2, setC2] = useState("S_ou_R");
  const [resultado, setResultado] = useState(null);
  const [corpo, setCorpo] = useState(null);
  const [erro, setErro] = useState("");
  const [calculando, setCalculando] = useState(false);
  const [assinaturaCalculada, setAssinaturaCalculada] = useState("");
  const topoResultado = useRef(null);

  const carregarExemplo = (lista, id, pesos) => {
    const e = lista.find((x) => x.id === id);
    const nomePesos = pesos && e.conjuntos_de_pesos[pesos] ? pesos : e.pesos_escolhido;
    setDados(paraFormulario({ ...e.problema, pesos: e.conjuntos_de_pesos[nomePesos] }));
    setExemplo({ id, pesos: nomePesos });
    setResultado(null);
    setErro("");
  };

  useEffect(() => {
    api.exemplos().then((lista) => { setExemplos(lista); carregarExemplo(lista, "alpinista"); })
      .catch((x) => setErro(x.message));
  }, []);

  const editar = (novo) => { setDados(novo); setExemplo(null); };

  async function importar(evento) {
    const arquivo = evento.target.files[0];
    evento.target.value = "";
    if (!arquivo) return;
    setErro("");
    try {
      const { problema } = await api.importarCsv(arquivo);
      setDados(paraFormulario(problema));
      setExemplo(null);
      setResultado(null);
    } catch (x) {
      setErro(x.message);
    }
  }

  async function calcular() {
    setErro("");
    try {
      const problema = paraApi(dados);
      const dqNum = dq.trim() === "" ? null : Number(dq.replace(",", "."));
      if (dqNum !== null && !(dqNum > 0)) throw new Error("A margem mínima (DQ) precisa ser um número maior que zero, ou ficar em branco.");
      const novoCorpo = { problema, parametros: { v, dq: dqNum, c2, normalizar_pesos: true } };
      setCalculando(true);
      const r = await api.resolver(novoCorpo);
      setCorpo(novoCorpo);
      setResultado(r);
      setAssinaturaCalculada(JSON.stringify({ dados, v, dq, c2 }));
      setTimeout(() => topoResultado.current?.focus(), 50);
    } catch (x) {
      setErro(x.message);
    } finally {
      setCalculando(false);
    }
  }

  const exSel = exemplos.find((e) => e.id === exemplo?.id);
  const assinatura = JSON.stringify({ dados, v, dq, c2 });
  const obsoleto = Boolean(resultado) && assinatura !== assinaturaCalculada;

  return (
    <>
      <header className="topo">
        <div>
          <h1>SAD VIKOR: decisão por compromisso</h1>
          <p>
            Compare alternativas com vários critérios que se contradizem, como preço e qualidade. O sistema indica a melhor escolha
            (ou um grupo de escolhas, quando não há vencedora clara) e mostra o que mudaria o resultado.
            Baseado em <a href={ARTIGO} target="_blank" rel="noreferrer">Opricovic &amp; Tzeng (2007)</a>.
          </p>
        </div>
      </header>

      <main>
        <section className="cartao" aria-labelledby="t1">
          <h2 id="t1"><span className="passo" aria-hidden="true">1</span> Seus dados</h2>
          <p className="ajuda">Comece por um exemplo dos artigos, importe um CSV ou preencha a tabela.</p>
          <div className="barra">
            <label htmlFor="ex">Exemplo:</label>
            <select id="ex" value={exemplo?.id ?? ""} onChange={(x) => x.target.value && carregarExemplo(exemplos, x.target.value)}>
              <option value="">(seus dados)</option>
              {exemplos.map((e) => <option key={e.id} value={e.id}>{e.nome}</option>)}
            </select>
            {exSel && Object.keys(exSel.conjuntos_de_pesos).length > 1 && (
              <>
                <label htmlFor="pw">Pesos:</label>
                <select id="pw" value={exemplo.pesos} onChange={(x) => carregarExemplo(exemplos, exemplo.id, x.target.value)}>
                  {Object.keys(exSel.conjuntos_de_pesos).map((k) => <option key={k} value={k}>{k}</option>)}
                </select>
              </>
            )}
            <label className="btn" style={{ cursor: "pointer" }}>
              Importar CSV
              <input type="file" accept=".csv,text/csv" onChange={importar} style={{ display: "none" }} />
            </label>
            <button className="link-btn" onClick={() => baixar(new Blob(["﻿" + MODELO_CSV], { type: "text/csv" }), "modelo_vikor.csv")}>
              Baixar modelo de CSV
            </button>
            <button className="link-btn" onClick={() => baixar(new Blob(["\ufeff" + dadosParaCsv(dados)], { type: "text/csv" }), "meus_dados_vikor.csv")}>
              Baixar meus dados (CSV)
            </button>
            <button className="link-btn" onClick={() => { setDados(vazio()); setExemplo(null); setResultado(null); }}>Começar do zero</button>
          </div>
          {exSel && <p className="aviso"><strong>{exSel.nome}.</strong> {exSel.descricao} Fonte: {exSel.fonte}.</p>}

          <TabelaDados dados={dados} setDados={editar} />

          <details>
            <summary>Opções avançadas</summary>
            <div className="opcoes">
              <label>
                <span>v = {v.toLocaleString("pt-BR")}: peso do grupo (maioria) em relação ao pior caso</span>
                <input type="range" min="0" max="1" step="0.05" value={v} onChange={(x) => setV(Number(x.target.value))} aria-label="Valor de v" />
                <small>0 considera só o pior caso; 1, só o conjunto. Os artigos usam 0,5.</small>
              </label>
              <label>
                <span>Vantagem mínima exigida (DQ)</span>
                <input type="text" inputMode="decimal" value={dq} placeholder="padrão: 1 ÷ (alternativas − 1)" onChange={(x) => setDq(x.target.value)} />
                <small>Deixe em branco para usar o padrão dos artigos.</small>
              </label>
              <label>
                <span>Regra de estabilidade (C2)</span>
                <select value={c2} onChange={(x) => setC2(x.target.value)}>
                  <option value="S_ou_R">A 1ª colocada é a melhor em S ou em R</option>
                  <option value="S_e_R">A 1ª colocada é a melhor em S e em R</option>
                </select>
              </label>
            </div>
          </details>

          {erro && <p className="erro" role="alert">{erro}</p>}
          <button className="btn principal" onClick={calcular} disabled={calculando}>{calculando ? "Calculando…" : "Calcular"}</button>
        </section>

        {resultado && (
          <>
            <section className="cartao" aria-labelledby="t2">
              <h2 id="t2" ref={topoResultado} tabIndex={-1}><span className="passo" aria-hidden="true">2</span> Resultado</h2>
              {obsoleto && (
                <p className="erro" role="status">
                  Os dados ou as opções mudaram desde o último cálculo. Clique em <strong>Calcular</strong> para atualizar o resultado abaixo.
                </p>
              )}
              <div className={obsoleto ? "obsoleto" : ""}><Resultado resultado={resultado} corpo={corpo} exemplo={exemplo} /></div>
            </section>
            <section className="cartao" aria-labelledby="t3">
              <h2 id="t3"><span className="passo" aria-hidden="true">3</span> E se algo mudar?</h2>
              <div className={obsoleto ? "obsoleto" : ""}><Analises corpo={corpo} resultado={resultado} /></div>
            </section>
          </>
        )}

        <section className="cartao glossario" aria-labelledby="t4">
          <details>
            <summary id="t4">Glossário: o que significam os termos</summary>
            <dl>{GLOSSARIO.map(([t, d]) => (<div key={t} style={{ display: "contents" }}><dt>{t}</dt><dd>{d}</dd></div>))}</dl>
          </details>
        </section>
      </main>

      <footer className="rodape">
        <div>
          Método VIKOR conforme Opricovic &amp; Tzeng (<a href="https://doi.org/10.1016/S0377-2217(03)00020-1" target="_blank" rel="noreferrer">2004</a>,{" "}
          <a href={ARTIGO} target="_blank" rel="noreferrer">2007</a>). Revisão da literatura: Mardani et al.{" "}
          (<a href="https://doi.org/10.3390/su8010037" target="_blank" rel="noreferrer">2016</a>).
        </div>
      </footer>
    </>
  );
}
