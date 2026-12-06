import { useState } from "react";
import { api } from "./api.js";
import Conferencia from "./Conferencia.jsx";
import { GraficoQ, GraficoSR } from "./Graficos.jsx";
import { baixar, fmt } from "./util.js";

function Condicao({ nome, texto, ok }) {
  return (
    <div className={`condicao ${ok ? "ok" : "falha"}`}>
      <strong>{ok ? "✓" : "✗"} {nome}</strong>
      {texto}
    </div>
  );
}

export default function Resultado({ resultado, corpo, exemplo }) {
  const [erro, setErro] = useState("");
  const [conferir, setConferir] = useState(false);
  const e = resultado.explicacao;

  async function exportar() {
    setErro("");
    try {
      baixar(await api.exportarCsv(corpo), "resultado_vikor.csv");
    } catch (x) {
      setErro(x.message);
    }
  }

  return (
    <div aria-live="polite">
      <div className="destaque">
        <h3>{e.titulo}</h3>
        <div className="pilulas">
          {resultado.solucao.map((nome, k) => (
            <span key={nome} className={`pilula ${k === 0 ? "solucao" : ""}`}>{nome}</span>
          ))}
        </div>
        {e.motivo ? <p>{e.motivo}</p> : (
          <p>Esta alternativa é a mais próxima do ideal e tem vantagem clara sobre a segunda colocada.</p>
        )}
      </div>

      <div className="condicoes">
        <Condicao nome="C1: vantagem aceitável" ok={resultado.c1} texto={e.c1} />
        <Condicao nome="C2: estabilidade" ok={resultado.c2} texto={e.c2} />
      </div>

      <div className="rolagem">
        <table>
          <caption className="ajuda" style={{ textAlign: "left" }}>Ranking por Q. Em Q, S e R, menor valor é melhor.</caption>
          <thead><tr><th>Posição</th><th>Alternativa</th><th>Q</th><th>S</th><th>R</th><th>No conjunto</th></tr></thead>
          <tbody>
            {resultado.ranking.map((r) => (
              <tr key={r.alternativa} className={r.no_conjunto ? "no-conjunto" : ""}>
                <td>{r.posicao}º</td><td>{r.alternativa}</td>
                <td className="num">{fmt(r.Q)}</td><td className="num">{fmt(r.S)}</td><td className="num">{fmt(r.R)}</td>
                <td>{r.no_conjunto ? "sim" : "não"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <details className="como-ler">
        <summary>Como ler esta tabela</summary>
        <ul>
          <li><strong>S</strong>: distância total até o melhor em todos os critérios. Menor é melhor.</li>
          <li><strong>R</strong>: distância até o melhor no pior critério da alternativa. Menor é melhor.</li>
          <li><strong>Q</strong>: junta S e R (com v = {fmt(resultado.v)}). A de menor Q lidera.</li>
          <li><strong>C1</strong>: a líder precisa superar a segunda por pelo menos DQ = {fmt(resultado.dq)} em Q.</li>
          <li><strong>C2</strong>: a líder também precisa ser a melhor em S ou em R.</li>
        </ul>
      </details>

      {resultado.avisos.map((a) => <p key={a} className="aviso">{a}</p>)}

      <div className="grade2">
        <GraficoQ resultado={resultado} />
        <GraficoSR resultado={resultado} />
      </div>

      <div className="barra">
        <button className="btn" onClick={exportar}>Baixar resultado (CSV)</button>
        {exemplo && (
          <button className="btn" onClick={() => setConferir(!conferir)} aria-expanded={conferir}>
            {conferir ? "Ocultar conferência" : "Conferir com o artigo"}
          </button>
        )}
      </div>
      {erro && <p className="erro" role="alert">{erro}</p>}
      {conferir && exemplo && <Conferencia exemplo={exemplo.id} pesos={exemplo.pesos} />}
    </div>
  );
}
