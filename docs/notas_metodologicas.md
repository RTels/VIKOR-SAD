# Notas metodológicas

Referências de verdade matemática: **[A]** Opricovic & Tzeng (2004), EJOR 156, 445–455, e **[B]** Opricovic & Tzeng (2007), EJOR 178, 514–529. O artigo **[C]**, Mardani et al. (2016), é revisão de literatura e não define algoritmo. Os valores de conferência foram digitados a partir das imagens das páginas dos artigos e ficam em `data/referencias_publicadas.json`.

## 1. Decisões de projeto

Os artigos deixam alguns pontos em aberto. Estas foram as escolhas adotadas, e todas podem ser trocadas sem mudar o código além do indicado.

| Decisão | Escolha | Onde mudar |
|---|---|---|
| Quando C1 e C2 falham juntas | Conjunto = união do conjunto de C1 com A(2) | `core.py`, bloco final de `vikor()` |
| Interface | CLI com modo interativo simples | `cli.py` |
| Limiar de C1 | DQ = 1/(J − 1), com parâmetro opcional `dq` | argumento `dq` de `vikor()` |
| Ideal | Extremos do conjunto de alternativas; `ideal_fixo=None` por padrão | argumento `ideal_fixo` de `vikor()` |

**Sobre a união com A(2).** Quando C1 falha, Q(A(2)) − Q(A(1)) < DQ, então A(2) já pertence ao conjunto de C1. A união, portanto, dá o mesmo resultado que o conjunto de C1. A regra foi mantida escrita no código para deixar a decisão explícita.

**`dq` opcional.** Na literatura posterior ao conjunto de artigos usa-se também DQ = min(0,25; 1/(J − 1)). Isso não consta em [A], [B] nem [C]. O parâmetro permite testar essa variante sem alterar o padrão.

## 2. Convenções da implementação

- **Convenção de ordem:** menor valor de S, R e Q é melhor. Os artigos escrevem "decreasing order" no passo (d), mas a melhor alternativa é a de menor Q.
- **Entrada:** `matriz[i][j]` é o critério i na alternativa j (n critérios × J alternativas). Tipos: `beneficio` ou `custo`.
- **Normalização linear:** dᵢⱼ = (f\*ᵢ − fᵢⱼ)/(f\*ᵢ − f⁻ᵢ). Com f\*ᵢ = f⁻ᵢ (critério constante), o termo vale 0 e há aviso.
- **Pesos:** normalizados para somar 1 por padrão (`normalizar_pesos=True`). Os pesos de W1 a W4 em [B] §5.2 são impressos sem normalizar (por exemplo, wᵢ = 1), mas os valores de S da Tabela 2 só coincidem com pesos normalizados. Há um teste que confirma isso (`test_pesos_nao_normalizados_nao_reproduzem_a_tabela_2`).
- **C2:** "A(1) é a melhor em S ou em R" (`c2="S_ou_R"`). A variante `"S_e_R"` exige as duas.
- **Condições com tolerância:** C1 vale se Q(A(2)) − Q(A(1)) ≥ DQ − `tol`. Q, S e R usam `tol` = 1e-9 nas comparações de empate.
- **Conjunto de compromisso:**
  - C1 e C2 valem: {A(1)}.
  - Só C2 falha: {A(1), A(2)}.
  - C1 falha: todas as alternativas com Q − Q(A(1)) < DQ (A(1), …, A(M)), mais A(2).
- **Q degenerado:** se S⁻ = S\* (ou R⁻ = R\*), o termo correspondente de Q é 0.

## 3. Divergências conhecidas com a literatura

Estas divergências foram encontradas ao reproduzir [A] e [B]. Nenhuma fórmula foi alterada para forçar coincidência.

1. **Intervalo de "solução única" do alpinista** ([A], p. 452): publicado 0,415 a 0,630 para w₁; o algoritmo como impresso (DQ = 0,5) dá 0,449 a 0,564. Com DQ = 0,25 dá 0,414 a 0,632, perto mas não igual. [A] não explica o cálculo. Coberto em `tests/test_sensitivity.py`: o teste do intervalo publicado é `xfail(strict=True)` e outro fixa o que o algoritmo produz (0,449 a 0,564).
2. **Drina W5** ([B], Tabelas 2 e 5): usando os pesos impressos na Tabela 5 (3 casas), quatro valores de Q diferem do publicado por 0,0028 a 0,0035, e S(A5) e R(A2) por 0,0005 e 0,0007. Pesos exatos derivados dos trade-offs não eliminam a diferença. Causa não identificada. O ranking e o conjunto de compromisso coincidem. Coberto em `tests/test_drina.py`: o teste de arredondamento exato é `xfail(strict=True)`, e outro teste fixa o limite de 0,004.
3. **TOPSIS W1, normalização linear, A6** ([B], Tabela 6): calculado 0,5848, publicado 0,59. Coberto em `tests/test_benchmarks.py`: o teste de arredondamento exato é `xfail(strict=True)` e outro limita a diferença a 0,006.
4. **Definição de estabilidade da Tabela 3** ([B]): reproduzida com "mesmo conjunto de compromisso" para W1 e "mesma alternativa em 1º por Q" para W4. [B] não declara isso. `estabilidade_peso(..., modo=...)` oferece os dois, e há teste mostrando que o modo errado não reproduz W4.
5. **Novos pesos a partir de trade-offs** ([B] §2(h)): a fórmula impressa usa trₖᵢ; os números da Tabela 5 só saem com trᵢₖ: wₖ = trᵢₖ·Δₖ·wᵢ / Δᵢ. Coberto por `test_formula_impressa_com_tr_ki_nao_reproduz_a_tabela_5`.
6. **Pesos sem normalizar** em [B] §5.2: ver a seção 2 acima.
7. **Truncamento em vez de arredondamento nas Tabelas 7 e 8** ([B], p. 524–525), pesos W1: seis entradas saem 0,0005 a 0,0006 acima do publicado, e o impresso coincide exatamente com o **truncamento** na terceira casa. São quatro de Π (A1×A3: 0,1205 contra 0,120; A4×A5: 0,1495 contra 0,149; A6×A3: 0,1195 contra 0,119; A6×A5: 0,1265 contra 0,126) e duas de d_jm (A4×A3: 0,7285 contra 0,728; A5×A1: 0,3635 contra 0,363). Os testes aceitam arredondamento ou truncamento nessas tabelas e um teste fixa exatamente essas seis posições.

## 3.1. Convenções dos métodos de comparação (`benchmarks.py`)

- **TOPSIS:** pesos normalizados. Normalização vetorial r = f/√Σf², ou linear de [A], Eq. (10): r = f/(f\* − f⁻) para benefício e f/(f⁻ − f\*) para custo, o que dá a amplitude do critério nos dois casos. Não é a distância dᵢⱼ do VIKOR. Critério sem amplitude ou coluna nula dá r = 0.
- **PROMETHEE:** função linear (tipo III) com ρᵢ = |f\*ᵢ − f⁻ᵢ|. O parâmetro é ρᵢ; o q do ELECTRE é outro. Φ = Φ⁺ − Φ⁻, maior é melhor. Identidade: Φⱼ = −J·Sⱼ + c, com c = Σₘ Sₘ (sinal negativo porque S menor é melhor).
- **ELECTRE II:** cⱼₘ é a soma dos pesos dos critérios em que j é pelo menos tão bom quanto m. dⱼₘ é o máximo de |sᵢ(j) − sᵢ(m)| nos critérios em que j é pior, dividido por C = maxᵢ wᵢ, com sᵢ(j) = wᵢ|fᵢⱼ − f⁻ᵢ|/Dᵢ. O índice global é d\*ⱼ = maxₘ dⱼₘ = Rⱼ/C. Não há relação exata entre cⱼ e Sⱼ.

## 3.2. Convenções da sensibilidade (`sensitivity.py`)

- **Sensibilidade ao v (cálculo próprio):** Q é linear em v, então `segmentos_v()` calcula os cortes **exatos**, sem grade: os v em que Qₐ = Q_b (inversão) ou Qₐ − Q_b = ±DQ (mudança de C1). Valores exatos no Drina: em W1 o líder é A5 em todo v e C1 passa a falhar em **v = 0,8034**; em W4 A5 e A3 trocam de lugar em **v = 0,4654**.
- **Estabilidade de pesos:** um peso por vez, w′ᵢ = λwᵢ e demais multiplicados por φ = (1 − λwᵢ)/(1 − wᵢ), com os pesos iniciais normalizados. A busca anda em passos de λ e refina a fronteira por bisecção, supondo região estável contínua.
- **Folga na Tabela 3:** [B] varreu o peso numa grade de passo desconhecido, então os testes aceitam diferença de até 0,0015 além do arredondamento do valor impresso (por exemplo, w₁ superior de W1: calculado 0,1859, publicado 0,185).
- **Trade-offs:** trᵢₖ = |Dᵢwₖ/(Dₖwᵢ)| com Dᵢ = |f\*ᵢ − f⁻ᵢ|. Critério constante dá infinito. Novos pesos: wₖ = trᵢₖ·Dₖ·wᵢ/Dᵢ, normalizados.

## 3.3. Entrada, saída e CLI (`io.py`, `relatorio.py`, `cli.py`)

- **Formatos:** JSON (ver `data/`) e CSV com colunas `criterio, tipo, peso, <alternativas>`. O CSV aceita `;` com decimal em vírgula (Excel em português) e tipos com ou sem acento.
- **Saída:** texto simples em colunas, com vírgula decimal, sem cor nem emoji, e a conclusão antes do detalhe. Os textos de interface ficam em `relatorio.py`, separados da leitura de argumentos em `cli.py`.
- **Erros:** toda falha de entrada vira `Erro: <o que houve>. <o que fazer>`, código de saída 2 e sem traceback.
- **Arquivos:** nenhuma gravação sobrescreve um arquivo existente sem `--sobrescrever`. O modo interativo grava as rodadas em `cenarios_<caso>_<data-hora>.json` (ou no caminho de `--cenarios`) a cada rodada.
- **Modo interativo:** mostra o resultado e os trade-offs, pergunta se o decisor quer informar novos valores, recalcula os pesos (wₖ = trᵢₖ·Dₖ·wᵢ/Dᵢ) e repete. Termina com Enter sem novos valores (resposta "N") ou com `q`.

## 3.4. Gráficos (`viz.py`)

- `matplotlib` é dependência opcional (`pip install matplotlib`). Sem ele, o comando `graficos` avisa como instalar; o restante do sistema funciona.
- Três gráficos: S × R com o ponto ideal das medidas (S\*, R\*); Q em função de v, com retas exatas, faixas em que C1 falha e pontos em que o líder muda; e Q por conjunto de pesos, um painel por conjunto.
- Vermelho marca a solução de compromisso e azul-petróleo marca as demais do conjunto. Marcadores, hachura e rótulos repetem essa informação, para não depender da cor.
- Pontos praticamente iguais (por exemplo, A1 e A2 em W1) ficam sobrepostos no S × R; o rótulo evita as colisões, mas não separa os marcadores.

## 3.5. API e interface web (`backend/app`, `frontend/`)

- **API:** FastAPI como camada fina sobre `vikor_sad`; as regras de cálculo não são reescritas. Erros de entrada viram HTTP 422 com `{"detail": "<o que houve e o que fazer>"}`, em português.
- **Limites de uso:** até 50 critérios e 200 alternativas por problema; análise de estabilidade de pesos até 15 critérios e 50 alternativas (cada critério custa cerca de meio segundo no caso do Drina); CSV de até 1 MB.
- **Sem estado:** nada é gravado no servidor. O estado fica no navegador e a API recebe o problema completo a cada chamada.
- **Gráficos:** vêm do navegador (Recharts) a partir dos dados da API. `viz.py` (matplotlib) continua só para a CLI.
- **Conferência com o artigo:** `/api/conferencia` compara cada valor calculado com o publicado em `data/referencias_publicadas.json`. Em Drina com W5 há 6 valores marcados como "diferença conhecida" (até 0,004); ver item 2 das divergências.
- **Deploy:** `Dockerfile` (site e API na mesma porta) e `vercel.json` com `api/index.py`. Não foram executados em um serviço real durante o desenvolvimento.

## 4. Limitações do método

- **Dependência do conjunto de alternativas:** f\* e f⁻ saem do conjunto dado. Incluir ou excluir uma alternativa pode mudar o ranking. A opção `ideal_fixo` evita isso, mas obriga o decisor a definir um ideal.
- **Relação linear** entre critério e utilidade (hipótese do método, [B] §2).
- **Agregação de critérios não comensuráveis** pede cautela ([B] §3.1).
- **Pesos** não têm significado econômico claro ([B] §3.3).

## 5. Tolerância dos testes

Os valores publicados ficam em `data/referencias_publicadas.json` como texto. O teste aceita o calculado se a diferença for no máximo meia unidade da última casa do valor impresso (por exemplo, 0,0005 para "0.473" e 0,05 para "0.7").
