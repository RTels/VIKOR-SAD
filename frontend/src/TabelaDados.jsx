// Tabela editável: uma linha por critério, uma coluna por alternativa.
export default function TabelaDados({ dados, setDados }) {
  const mudar = (parcial) => setDados({ ...dados, ...parcial });
  const trocar = (lista, i, valor) => lista.map((x, k) => (k === i ? valor : x));

  const setCelula = (i, j, valor) =>
    mudar({ matriz: dados.matriz.map((linha, a) => (a === i ? trocar(linha, j, valor) : linha)) });

  const addAlternativa = () =>
    mudar({
      alternativas: [...dados.alternativas, `A${dados.alternativas.length + 1}`],
      matriz: dados.matriz.map((l) => [...l, ""]),
    });
  const removerAlternativa = (j) =>
    mudar({
      alternativas: dados.alternativas.filter((_, k) => k !== j),
      matriz: dados.matriz.map((l) => l.filter((_, k) => k !== j)),
    });
  const addCriterio = () =>
    mudar({
      criterios: [...dados.criterios, `Critério ${dados.criterios.length + 1}`],
      tipos: [...dados.tipos, "beneficio"],
      pesos: [...dados.pesos, "1"],
      matriz: [...dados.matriz, dados.alternativas.map(() => "")],
    });
  const removerCriterio = (i) =>
    mudar({
      criterios: dados.criterios.filter((_, k) => k !== i),
      tipos: dados.tipos.filter((_, k) => k !== i),
      pesos: dados.pesos.filter((_, k) => k !== i),
      matriz: dados.matriz.filter((_, k) => k !== i),
    });

  return (
    <>
      <p className="dica-rolagem">Deslize a tabela para o lado para ver todas as colunas.</p>
      <div className="rolagem">
        <table className="dados">
          <caption className="ajuda" style={{ textAlign: "left", captionSide: "top" }}>
            Cada linha é um critério; cada coluna é uma alternativa. Escolha se, em cada critério, é melhor o valor maior ou o menor.
          </caption>
          <thead>
            <tr>
              <th scope="col">Critério</th>
              <th scope="col">O que é melhor?</th>
              <th scope="col">Peso</th>
              {dados.alternativas.map((nome, j) => (
                <th scope="col" key={j}>
                  <input type="text" aria-label={`Nome da alternativa ${j + 1}`} value={nome}
                         onChange={(e) => mudar({ alternativas: trocar(dados.alternativas, j, e.target.value) })} />
                  {dados.alternativas.length > 2 && (
                    <button className="remover" aria-label={`Remover alternativa ${nome}`} onClick={() => removerAlternativa(j)}>×</button>
                  )}
                </th>
              ))}
              <th scope="col"><span className="visually-hidden" style={{ position: "absolute", left: "-9999px" }}>Remover critério</span></th>
            </tr>
          </thead>
          <tbody>
            {dados.criterios.map((crit, i) => (
              <tr key={i}>
                <td>
                  <input type="text" aria-label={`Nome do critério ${i + 1}`} value={crit}
                         onChange={(e) => mudar({ criterios: trocar(dados.criterios, i, e.target.value) })} />
                </td>
                <td>
                  <select aria-label={`Sentido do critério ${crit}`} value={dados.tipos[i]}
                          onChange={(e) => mudar({ tipos: trocar(dados.tipos, i, e.target.value) })}>
                    <option value="beneficio">Quanto maior, melhor</option>
                    <option value="custo">Quanto menor, melhor</option>
                  </select>
                </td>
                <td>
                  <input type="number" step="any" min="0" aria-label={`Peso do critério ${crit}`} value={dados.pesos[i]}
                         onChange={(e) => mudar({ pesos: trocar(dados.pesos, i, e.target.value) })} />
                </td>
                {dados.alternativas.map((alt, j) => (
                  <td key={j}>
                    <input type="number" step="any" aria-label={`${crit}, ${alt}`} value={dados.matriz[i][j]}
                           onChange={(e) => setCelula(i, j, e.target.value)} />
                  </td>
                ))}
                <td>
                  {dados.criterios.length > 1 && (
                    <button className="remover" aria-label={`Remover critério ${crit}`} onClick={() => removerCriterio(i)}>×</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="barra" style={{ marginTop: 12 }}>
        <button className="btn pequeno" onClick={addAlternativa}>+ Alternativa</button>
        <button className="btn pequeno" onClick={addCriterio}>+ Critério</button>
      </div>
    </>
  );
}
