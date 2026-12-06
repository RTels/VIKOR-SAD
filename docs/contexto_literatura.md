# Contexto da literatura

Este documento resume o artigo **[C]**, Mardani, Zavadskas, Govindan, Senin e Jusoh (2016), *VIKOR Technique: A Systematic Review of the State of the Art Literature on Methodologies and Applications*, Sustainability 8(1), 37. Ele é uma revisão e **não define algoritmo**. A matemática do sistema segue **[A]** Opricovic & Tzeng (2004) e **[B]** Opricovic & Tzeng (2007). Os números abaixo foram conferidos nas imagens das páginas dos PDFs (Tabelas 1 e 17 de [C]).

## Origem do método
O VIKOR foi desenvolvido por Opricovic em tese de doutorado de 1979, com primeira aplicação em 1980 ([C], §1). [A] e [B] citam Duckstein & Opricovic (1980) para a medida L_p e Yu (1973) e Zeleny (1982) para a programação de compromisso em que o método se apoia.

## O que a revisão cobre
- 176 artigos, de 2004 a 2015, em 83 periódicos (Web of Science e Scopus).
- 15 áreas de aplicação (Tabela 1 de [C]).
- Técnicas combinadas com o VIKOR ou comparadas com ele (Tabela 17 de [C]).

### Áreas de aplicação (Tabela 1)
| Área | Artigos |
|---|---|
| Manufatura | 18 |
| Seleção de materiais | 17 |
| Marketing | 15 |
| Gestão da construção | 14 |
| Avaliação de desempenho | 14 |
| Risco e finanças | 14 |
| Sustentabilidade e energia renovável | 13 |
| Cadeia de suprimentos | 12 |
| Recursos humanos | 11 |
| Gestão de operações | 10 |
| Qualidade de serviço | 5 |
| Saúde | 5 |
| Turismo | 4 |
| Recursos hídricos | 3 |
| Outras áreas | 21 |

Soma: 176. O texto da conclusão de [C] fala em 22 artigos em "outras áreas"; a Tabela 1 (21) é a que fecha o total.

### Técnicas combinadas ou comparadas (Tabela 17)
TOPSIS e fuzzy TOPSIS (38), ANP e fuzzy ANP (33), AHP e fuzzy AHP (32), DEMATEL e fuzzy DEMATEL (27), operadores de agregação (15), entropia (12), PROMETHEE (10), GRA (10), ELECTRE (8), SAW (5), Delphi e fuzzy Delphi (5). Outros 67 artigos usam só VIKOR ou fuzzy VIKOR.

## Extensões descritas em [C], §2
Fuzzy (números fuzzy triangulares), intervalar, fuzzy intuicionista, fuzzy hesitante, neutrosófica e híbridos com AHP, ANP, DEMATEL, GRA, entropia e operadores de agregação, além de um VIKOR com teoria da perspectiva. Nenhuma delas faz parte deste sistema.

## Fora do escopo deste sistema
- Variantes fuzzy, intervalares, intuicionistas, hesitantes e neutrosóficas.
- Decisão em grupo.
- Geração de alternativas.
- Combinação com métodos de pesos objetivos (entropia) ou de comparação de critérios (AHP, ANP, DEMATEL).

São caminhos naturais para trabalhos futuros: o núcleo (`core.py`) recebe uma matriz de números reais e pode ser reaproveitado depois de uma etapa de defuzzificação ou de derivação de pesos.

## Cuidado com a Figura 1 de [C]
[C] mostra um fluxograma do VIKOR, "adotado de [97]" (Anvari et al.), com notação diferente de [A] e [B]: usa f⁺ no lugar de f\*, escreve DQ como 1/(n − 1) com n sendo as alternativas, tem Sᵢ com wⱼ duas vezes e não mostra a condição C2. Por isso a matemática deste sistema vem de [A] e [B].

## Referências
- **[A]** Opricovic, S.; Tzeng, G.-H. (2004). Compromise solution by MCDM methods: a comparative analysis of VIKOR and TOPSIS. *European Journal of Operational Research* 156(2), 445–455.
- **[B]** Opricovic, S.; Tzeng, G.-H. (2007). Extended VIKOR method in comparison with outranking methods. *European Journal of Operational Research* 178(2), 514–529.
- **[C]** Mardani, A.; Zavadskas, E. K.; Govindan, K.; Senin, A. A.; Jusoh, A. (2016). VIKOR technique: a systematic review of the state of the art literature on methodologies and applications. *Sustainability* 8(1), 37.
