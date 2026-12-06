import { useEffect, useState } from "react";
import { api } from "./api.js";
import { fmt } from "./util.js";

// Compara os valores calculados com os publicados no artigo de origem do exemplo.
export default function Conferencia({ exemplo, pesos }) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    setDados(null);
    api.conferencia(exemplo, pesos).then(setDados).catch((x) => setErro(x.message));
  }, [exemplo, pesos]);

  if (erro) return <p className="erro" role="alert">{erro}</p>;
  if (!dados) return <p className="carregando">Conferindo com o artigo…</p>;
  const r = dados.resumo;
  return (
    <section aria-label="Conferência com o artigo">
      <h3>Conferência com o artigo</h3>
      <p className="ajuda">
        {dados.nome} ({dados.fonte}), pesos {dados.pesos}. Valores publicados comparados com os calculados aqui,
        usando a última casa decimal impressa no artigo.
      </p>
      <p>
        <strong>{r.confere}</strong> valores conferem
        {r["diferença conhecida"] > 0 && <>, <strong>{r["diferença conhecida"]}</strong> têm diferença conhecida</>}
        {r["não confere"] > 0 && <>, <strong>{r["não confere"]}</strong> não conferem</>}.
        Conjunto de compromisso: {dados.conjunto.calculado.join(", ")} (publicado: {dados.conjunto.publicado.join(", ")}):{" "}
        <strong>{dados.conjunto.confere ? "confere" : "NÃO confere"}</strong>.
      </p>
      {dados.observacao && <p className="aviso">{dados.observacao}</p>}
      <div className="rolagem">
        <table>
          <thead><tr><th>Medida</th><th>Alternativa</th><th>Calculado</th><th>Publicado</th><th>Diferença</th><th>Situação</th></tr></thead>
          <tbody>
            {dados.itens.map((it) => (
              <tr key={it.medida + it.alternativa}>
                <td>{it.medida}</td><td>{it.alternativa}</td>
                <td className="num">{fmt(it.calculado, 4)}</td><td className="num">{it.publicado.replace(".", ",")}</td>
                <td className="num">{fmt(it.diferenca, 4)}</td><td>{it.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
