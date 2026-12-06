// Explicações curtas dos termos técnicos, em linguagem simples.
export const GLOSSARIO = [
  ["Alternativa", "Cada opção que você está comparando (um carro, um projeto, um fornecedor)."],
  ["Critério", "Cada aspecto usado para comparar as opções (preço, qualidade, risco)."],
  ["Peso", "A importância que você dá a cada critério. Pesos maiores influenciam mais o resultado."],
  ["S (utilidade de grupo)", "Mede o quanto uma alternativa fica longe do melhor em todos os critérios somados. Menor é melhor."],
  ["R (arrependimento)", "Mede o quanto a alternativa fica longe do melhor no pior critério dela. Menor é melhor."],
  ["Q (índice de compromisso)", "Junta S e R em um número só. A alternativa com menor Q é a candidata a melhor escolha."],
  ["v", "Quanto peso dar ao grupo (S) em relação ao pior caso (R). Com 0,5, os dois contam igual, como nos artigos."],
  ["C1 (vantagem aceitável)", "A primeira colocada precisa ter uma vantagem mínima sobre a segunda. Se não tiver, não dá para dizer que há uma vencedora."],
  ["DQ", "A vantagem mínima exigida em C1. O padrão é 1 dividido por (número de alternativas − 1)."],
  ["C2 (estabilidade)", "A primeira colocada também precisa ser a melhor em S ou em R. Isso mostra que a escolha não depende só da combinação feita em Q."],
  ["Conjunto de compromisso", "Quando C1 ou C2 falham, o método indica um grupo de alternativas em vez de uma só."],
  ["Trade-off", "Quantas unidades de um critério o modelo considera equivalentes a 1 unidade de outro."],
];
