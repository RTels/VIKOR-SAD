import { useEffect, useState } from "react";
import { api } from "./api.js";
import { GraficoV } from "./Graficos.jsx";
import { fmt } from "./util.js";

// Hook simples: executa a chamada uma vez por abertura da aba e guarda estado de carregamento/erro.
function useChamada(executar, dependencia, automatico = true) {
  const [estado, setEstado] = useState({ dados: null, erro: "", carregando: false });
  const chamar = () => {
    setEstado({ dados: null, erro: "", carregando: true });
    executar().then((dados) => setEstado({ dados, erro: "", carregando: false }))
      .catch((x) => setEstado({ dados: null, erro: x.message, carregando: false }));
  };
  useEffect(() => { if (automatico) chamar(); else setEstado({ dados: null, erro: "", carregando: false }); }, [dependencia]); // eslint-disable-line
  return [estado, chamar];
}

const Estado = ({ e, aguardando }) =>
  e.erro ? <p className="erro" role="alert">{e.erro}</p> :
  e.carregando ? <p className="carregando" role="status">{aguardando || "Calculando…"}</p> : null;

function AbaV({ corpo, resultado }) {
  const [e] = useChamada(() => api.sensibilidadeV(corpo), JSON.stringify(corpo));
  return (
    <div>
      <p className="ajuda">
        Cálculo próprio: os artigos usam sempre v = 0,5. Aqui você vê o que acontece com qualquer v entre 0 e 1.
        Com v = 0, só o arrependimento (R) conta; com v = 1, só a utilidade de grupo (S). Q (menor é melhor) varia em linha reta com v, então os pontos de mudança abaixo são exatos.
      </p>
      <Estado e={e} />
      {e.dados && (
        <>
          <GraficoV sens={e.dados} resultado={resultado} />
          <h3>Onde o resultado muda</h3>
          {e.dados.eventos.length === 0 ? <p>O resultado não muda em nenhum valor de v.</p> : (
            <ul>{e.dados.eventos.map((x) => <li key={x.v}><strong>v = {fmt(x.v, 4)}:</strong> {x.descricao}.</li>)}</ul>
          )}
          <div className="rolagem">
            <table>
              <caption className="ajuda" style={{ textAlign: "left" }}>Faixas de v em que o resultado é o mesmo</caption>
              <thead><tr><th>Faixa de v</th><th>Líder</th><th>C1</th><th>Conjunto de compromisso</th></tr></thead>
              <tbody>
                {e.dados.segmentos.map((s) => (
                  <tr key={s.v_ini}>
                    <td>{fmt(s.v_ini, 4)} a {fmt(s.v_fim, 4)}</td><td>{s.lider}</td>
                    <td>{s.c1 ? "atendida" : "NÃO atendida"}</td><td>{s.conjunto.join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

function AbaPesos({ corpo }) {
  const [modo, setModo] = useState("conjunto");
  const [e, calcular] = useChamada(() => api.sensibilidadePesos({ ...corpo, modo }), JSON.stringify(corpo) + modo, false);
  return (
    <div>
      <p className="ajuda">
        Até onde cada peso pode subir ou descer, um de cada vez (os outros mantêm suas proporções), antes de o resultado mudar.
      </p>
      <div className="barra">
        <label htmlFor="modo">Considerar que o resultado mudou quando:</label>
        <select id="modo" value={modo} onChange={(x) => setModo(x.target.value)}>
          <option value="conjunto">o conjunto de compromisso mudar</option>
          <option value="lider">a alternativa em 1º lugar mudar</option>
        </select>
        <button className="btn" onClick={calcular} disabled={e.carregando}>Calcular</button>
      </div>
      <Estado e={e} aguardando="Calculando as faixas (pode levar alguns segundos)…" />
      {e.dados && (
        <div className="rolagem">
          <table>
            <caption className="ajuda" style={{ textAlign: "left" }}>Faixa de peso em que o resultado não muda (barra de 0 a 1; marca vermelha = peso atual)</caption>
            <thead><tr><th>Critério</th><th>Peso atual</th><th>Faixa estável</th><th aria-hidden="true">0 → 1</th></tr></thead>
            <tbody>
              {e.dados.intervalos.map((i) => (
                <tr key={i.criterio}>
                  <td>{i.criterio}</td><td className="num">{fmt(i.peso_inicial)}</td>
                  <td>{fmt(i.w_inf)} a {fmt(i.w_sup)}</td>
                  <td aria-hidden="true">
                    <div className="faixa"><i style={{ left: `${i.w_inf * 100}%`, width: `${(i.w_sup - i.w_inf) * 100}%` }} />
                      <b style={{ left: `${i.peso_inicial * 100}%` }} /></div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function AbaTradeoffs({ corpo, criterios }) {
  const [ref, setRef] = useState(0);
  const [meus, setMeus] = useState({});
  const [novo, setNovo] = useState(null);
  const [e] = useChamada(() => api.tradeoffs({ ...corpo, criterio_referencia: ref }), JSON.stringify(corpo) + ref);
  useEffect(() => { setMeus({}); setNovo(null); }, [JSON.stringify(corpo), ref]); // eslint-disable-line
  const [r, recalcular] = useChamada(() => {
    const tr = e.dados.tradeoffs.map((t, k) => (k === ref ? 1 : meus[k] !== undefined && meus[k] !== "" ? Number(String(meus[k]).replace(",", ".")) : t.valor ?? 0));
    return api.tradeoffs({ ...corpo, criterio_referencia: ref, tr });
  }, "manual", false);
  useEffect(() => { if (r.dados) setNovo(r.dados); }, [r.dados]);

  return (
    <div>
      <p className="ajuda">
        O modelo trata os critérios como equivalentes em certas proporções. Veja quantas unidades do critério de referência
        valem 1 unidade de cada outro, e informe suas próprias proporções para recalcular os pesos.
      </p>
      <div className="barra">
        <label htmlFor="ref">Critério de referência:</label>
        <select id="ref" value={ref} onChange={(x) => setRef(Number(x.target.value))}>
          {criterios.map((c, i) => <option key={c} value={i}>{c}</option>)}
        </select>
      </div>
      <Estado e={e} />
      {e.dados && (
        <>
          <div className="rolagem">
            <table>
              <caption className="ajuda" style={{ textAlign: "left" }}>
                Quantas unidades de “{e.dados.referencia}” valem 1 unidade de cada critério
              </caption>
              <thead><tr><th>Critério</th><th>Valor no modelo</th><th>Seu valor</th></tr></thead>
              <tbody>
                {e.dados.tradeoffs.map((t, k) => (
                  <tr key={t.criterio}>
                    <td>{t.criterio}{k === ref ? " (referência)" : ""}</td>
                    <td className="num">{t.valor === null ? "sem valor (critério constante)" : fmt(t.valor, 2)}</td>
                    <td>
                      {k === ref || t.valor === null ? "—" : (
                        <input type="number" step="any" min="0" aria-label={`Seu valor para ${t.criterio}`}
                               placeholder={fmt(t.valor, 2)} value={meus[k] ?? ""}
                               onChange={(x) => setMeus({ ...meus, [k]: x.target.value })} />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="barra" style={{ marginTop: 12 }}>
            <button className="btn" onClick={recalcular} disabled={r.carregando}>Recalcular com meus valores</button>
          </div>
          <Estado e={r} />
          {novo && novo.resultado && (
            <div>
              <h3>Novo resultado</h3>
              <p><strong>{novo.resultado.explicacao.titulo}</strong></p>
              <p className="ajuda">Ranking: {novo.resultado.ranking.map((x) => x.alternativa).join(" › ")}</p>
              <div className="rolagem">
                <table>
                  <thead><tr><th>Critério</th><th>Novo peso</th></tr></thead>
                  <tbody>{criterios.map((c, i) => <tr key={c}><td>{c}</td><td className="num">{fmt(novo.novos_pesos[i])}</td></tr>)}</tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function AbaComparacao({ corpo }) {
  const [e] = useChamada(() => api.comparacao(corpo), JSON.stringify(corpo));
  return (
    <div>
      <p className="ajuda">
        O mesmo problema resolvido por outros métodos conhecidos. Em TOPSIS (C*) e PROMETHEE (Φ), maior é melhor; nos índices do ELECTRE II (d*), menor é melhor.
      </p>
      <Estado e={e} />
      {e.dados && (
        <>
          <div className="rolagem">
            <table>
              <thead><tr><th>Alternativa</th><th>Q (VIKOR)</th><th>C* vetorial</th><th>C* linear</th><th>Φ</th><th>d*</th></tr></thead>
              <tbody>
                {e.dados.tabela.map((l) => (
                  <tr key={l.alternativa}>
                    <td>{l.alternativa}</td><td className="num">{fmt(l.Q)}</td><td className="num">{fmt(l.C_vetorial)}</td>
                    <td className="num">{fmt(l.C_linear)}</td><td className="num">{fmt(l.Phi)}</td><td className="num">{fmt(l.d_estrela)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>Melhor alternativa por método: {Object.entries(e.dados.melhores).map(([m, a]) => `${m}: ${a}`).join("; ")}.</p>
          <p className="ajuda">
            Verificação nos seus dados: PROMETHEE Φ = −J·S + c (diferença máxima {e.dados.identidades.promethee_phi.toExponential(1)});
            Índice d* do ELECTRE II = R/máx(w) (diferença máxima {e.dados.identidades.electre_d.toExponential(1)}).
          </p>
        </>
      )}
    </div>
  );
}

const ABAS = [["v", "E se eu mudar o v?"], ["pesos", "E se eu mudar um peso?"], ["tradeoffs", "Trade-offs"], ["comparacao", "Outros métodos"]];

export default function Analises({ corpo, resultado }) {
  const [aba, setAba] = useState("v");
  return (
    <div>
      <div className="abas" role="tablist" aria-label="Análises">
        {ABAS.map(([id, rotulo], k) => (
          <button key={id} role="tab" id={`aba-${id}`} aria-selected={aba === id} aria-controls="painel" className="aba"
                  tabIndex={aba === id ? 0 : -1} onClick={() => setAba(id)}
                  onKeyDown={(e) => {
                    const passo = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
                    if (!passo) return;
                    const novo = ABAS[(k + passo + ABAS.length) % ABAS.length][0];
                    setAba(novo);
                    document.getElementById(`aba-${novo}`)?.focus();
                  }}>{rotulo}</button>
        ))}
      </div>
      <div role="tabpanel" id="painel" aria-labelledby={`aba-${aba}`}>
        {aba === "v" && <AbaV corpo={corpo} resultado={resultado} />}
        {aba === "pesos" && <AbaPesos corpo={corpo} />}
        {aba === "tradeoffs" && <AbaTradeoffs corpo={corpo} criterios={resultado.criterios} />}
        {aba === "comparacao" && <AbaComparacao corpo={corpo} />}
      </div>
    </div>
  );
}
