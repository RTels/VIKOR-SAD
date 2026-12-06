import { Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter,
         ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { COR, estiloAlternativa, fmt } from "./util.js";

const eixoNum = (x) => fmt(x, 2).replace(/,00$/, "").replace(/(,\d)0$/, "$1");

// Q por alternativa (menor é melhor). Alternativas do conjunto de compromisso levam "✓" no nome.
export function GraficoQ({ resultado }) {
  const dados = resultado.alternativas.map((nome) => {
    const r = resultado.ranking.find((x) => x.alternativa === nome);
    return { nome: r.no_conjunto ? `${nome} ✓` : nome, Q: r.Q, cor: estiloAlternativa(resultado, nome) };
  });
  return (
    <div className="grafico" role="img" aria-label={`Gráfico de barras do índice Q. Menor é melhor. Solução: ${resultado.solucao.join(", ")}.`}>
      <h3>Índice Q (menor é melhor)</h3>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={dados} margin={{ top: 16, right: 10, left: 0, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="nome" /><YAxis tickFormatter={eixoNum} domain={[0, 1]} />
          <Tooltip formatter={(v) => fmt(v)} />
          <Bar dataKey="Q" isAnimationActive={false} minPointSize={4}>
            {dados.map((d) => <Cell key={d.nome} fill={d.cor} />)}
            <LabelList dataKey="Q" position="top" formatter={(v) => fmt(v)} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <p className="legenda">Vermelho: solução de compromisso. Azul e ✓: demais do conjunto. Cinza: demais alternativas.</p>
    </div>
  );
}

// S x R: quanto mais perto do canto inferior esquerdo, melhor.
export function GraficoSR({ resultado }) {
  const grupos = {};
  resultado.ranking.forEach((r) => {
    const chave = `${r.S.toFixed(9)}|${r.R.toFixed(9)}`;
    (grupos[chave] = grupos[chave] || { x: r.S, y: r.R, nomes: [] }).nomes.push(r.alternativa);
  });
  const dados = Object.values(grupos).map((g) => ({
    x: g.x, y: g.y, cor: estiloAlternativa(resultado, g.nomes[0]),
    nome: g.nomes.map((n) => (resultado.solucao.includes(n) ? `${n} ✓` : n)).join(", "),
  }));
  return (
    <div className="grafico" role="img" aria-label="Gráfico de dispersão de S contra R. Perto do canto inferior esquerdo é melhor.">
      <h3>S × R (perto do canto inferior esquerdo é melhor)</h3>
      <ResponsiveContainer width="100%" height={280}>
        <ScatterChart margin={{ top: 16, right: 24, left: 0, bottom: 20 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="x" name="S" tickFormatter={eixoNum} domain={["auto", "auto"]}
                 label={{ value: "S (utilidade de grupo)", position: "insideBottom", offset: -10 }} />
          <YAxis type="number" dataKey="y" name="R" tickFormatter={eixoNum} domain={["auto", "auto"]}
                 label={{ value: "R (arrependimento)", angle: -90, position: "insideLeft" }} />
          <Tooltip formatter={(v) => fmt(v)} cursor={{ strokeDasharray: "3 3" }} />
          <Scatter data={dados} isAnimationActive={false}>
            {dados.map((d) => <Cell key={d.nome} fill={d.cor} />)}
            <LabelList dataKey="nome" position="top" />
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}

// Q em função de v: retas exatas, com os pontos de mudança.
export function GraficoV({ sens, resultado }) {
  const dados = [0, 1].map((v) => {
    const ponto = { v };
    sens.retas.forEach((r) => { ponto[r.alternativa] = v === 0 ? r.q0 : r.q1; });
    return ponto;
  });
  return (
    <div className="grafico" role="img" aria-label="Gráfico de Q em função de v, uma reta por alternativa.">
      <ResponsiveContainer width="100%" height={340}>
        <LineChart data={dados} margin={{ top: 22, right: 24, left: 0, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" dataKey="v" domain={[0, 1]} tickFormatter={eixoNum}
                 label={{ value: "v", position: "insideBottom", offset: -4 }} />
          <YAxis domain={[0, 1]} tickFormatter={eixoNum} label={{ value: "Q", angle: -90, position: "insideLeft" }} />
          <Tooltip formatter={(x) => fmt(x)} labelFormatter={(v) => `v = ${fmt(v, 2)}`} />
          <Legend verticalAlign="bottom" height={40} wrapperStyle={{ paddingTop: 18 }} />
          {sens.eventos.map((e) => (
            <ReferenceLine key={e.v} x={e.v} stroke="#1E293B" strokeDasharray="5 4"
                           label={{ value: `v = ${fmt(e.v, 4)}`, position: "top", fontSize: 11 }} />
          ))}
          <ReferenceLine x={sens.v_informado} stroke="#64748B" strokeDasharray="2 3"
                         label={{ value: "seu v", position: "insideTopRight", fontSize: 11 }} />
          {sens.retas.map((r) => {
            const dest = r.alternativa === resultado.solucao[0] || resultado.solucao.includes(r.alternativa);
            return (
              <Line key={r.alternativa} dataKey={r.alternativa} type="linear" dot={false} isAnimationActive={false}
                    stroke={estiloAlternativa(resultado, r.alternativa)} strokeWidth={dest ? 3 : 1.6}
                    strokeDasharray={dest ? undefined : "6 4"} />
            );
          })}
        </LineChart>
      </ResponsiveContainer>
      <p className="legenda">Linha cheia: alternativas do conjunto de compromisso em v informado. Tracejada: demais. Linhas verticais: pontos exatos em que algo muda.</p>
    </div>
  );
}
