# EP1: Planejamento com Sokoban

O programa lê um `entrada.txt`, executa **Dijkstra**, **Ganancioso (Greedy Best‑First)** e **A\***, imprime o custo total no terminal e gera três arquivos:

- `dijkstra.txt`
- `ganancioso.txt`
- `a_estrela.txt`

Cada arquivo contém:

1) Estado final 
2) Sequência de movimentos (⬆️⬇️⬅️➡️)
3) Quantidade de movimentos

---

## 1) Modelagem do Problema

### Elementos do grid

- **Agente:** 🙎
- **Vazio:** ⚪️
- **Barreira:** 🧱
- **Alvo:** 🟢
- **Caixas:** `1️⃣..9️⃣` (o dígito é o **peso X** da caixa)

### Regras de custo

- **Mover sem carregar caixa:** custo = **1**
- **Mover carregando caixa de peso X:** custo = **1 + X**

> Observação: o custo otimizado é a soma dos custos de transição ao longo do caminho.

---

## 2) Espaço de Estados e Ações

### Estado

Um estado é representado por:

```text
Estado(agente, carregado, caixas)
```

- `agente`: posição linear do agente (r*M + c)
- `com_carga`: índice da caixa carregada (ou `-1` se não carrega)
- `boxes`: tupla com as posições das caixas (posição linear). Se uma caixa está carregada, sua posição é `-1`.

Isso é **imutável** (dataclass `frozen=True`) e portanto pode ser usado como chave em `dict`/`set`.

### Ações possíveis (Função Sucessora)

O gerador de sucessores (`Problem.successors`) produz transições no formato:

```text
(next_state, step_cost, action)
```

onde `action` é uma tupla `("MOVER"|"SOLTAR"|"PEGAR", seta_ou_None, peso_transportado_no_passo)`.

Regras implementadas:

1. **MOVE** (4 direções):
   - Se **não carrega**:
     - Move para célula vazia/alvo: custo 1
     - Move para célula com caixa: custo 1 e **passa a carregar** a caixa (a caixa sai do grid e vira `carried`)
   - Se **carrega**:
     - Move para célula vazia/alvo (não pode entrar em célula com outra caixa): custo 1 + W

2. **DROP**:
   - Se carrega, pode soltar a caixa na célula atual (desde que não haja outra caixa ali): custo 0.

3. **PICKUP**:
   - Se não carrega e está “em cima” de uma caixa (após um DROP), pode recolhê‑la novamente: custo 0.

> Por que o MOVE “pegando” a caixa é assim? Para evitar “teleporte” (pegar adjacente e soltar sem mover), garantindo que a caixa só muda de posição no grid **quando o agente realmente se desloca carregando**.

---

## 3) Função Objetivo (Objetivo / Goal Test)

O estado final é atingido quando:

1) **Todas as posições 🟢 estão ocupadas por caixas**, e
2) **não existe caixa carregada**, e
3) **o agente não está na mesma célula que alguma caixa** (mantém a regra “1 entidade por célula” na saída).

Implementado em `Problem.is_goal`.

---

## 4) Função de Custo

Implementada na própria função sucessora:

- `MOVER` sem caixa → `1`
- `MOVER' com caixa de peso W → `1 + W`
- `SOLTAR` / `PEGAR` → `0`

O programa também calcula e reporta **∑W deslocados** (somatório do peso W para cada passo carregando), pois o enunciado menciona explicitamente essa métrica.

---

## 5) Heurística (A\*) e Admissibilidade

### Definição

Para A\*, usamos uma heurística **admissível** baseada em um relaxamento:

- Ignoramos barreiras (🧱)
- Ignoramos o custo do agente se reposicionar para buscar caixas
- Estimamos o custo mínimo para levar cada caixa restante a algum alvo restante via **Manhattan**

Matematicamente:

\[
h(s) = \min_{\text{matching}} \sum_{i \in \text{boxes}} (1+W_i) \cdot d_{Manhattan}(pos_i, alvo_{\pi(i)})
\]

Para garantir o “matching 1‑para‑1” entre caixas e alvos (há uma caixa por alvo), calculamos o mínimo por **DP de bitmask** (até 9 caixas → no máximo 2⁹ = 512 estados na DP).

### Por que é admissível?

Porque cada termo usa **Manhattan**, que é um **lower bound** da distância real em um grid com obstáculos (ignorar barreiras só pode reduzir a distância). Além disso, ignorar reposicionamento do agente também só reduz o custo estimado.

Logo, `h(s)` **nunca superestima** o custo ótimo restante, então A\* permanece ótimo.

---

## 6) Como os algoritmos salvam estados internamente

Todos os algoritmos usam:

- `best_g[state]`: melhor custo `g` encontrado até agora
- `came_from[state] = (prev_state, action)`: para reconstruir o caminho
- `heapq` como fila de prioridade

Diferença está na prioridade:

- **Dijkstra:** prioridade = `g`
- **Ganancioso (Greedy Best‑First):** prioridade = `h`
- **A\*:** prioridade = `g + h`

Além disso, como `best_g` pode ser atualizado, o código suporta “reabertura” de estados, o que é importante em A\* quando a heurística não é consistente.

---

## 7) Execução

### Rodar normalmente (gera 3 arquivos)

```bash
python solucao.py entrada.txt
```

Opcionalmente:

```bash
python solucao.py entrada.txt --outdir saidas
python solucao.py entrada.txt --animate
```

### Benchmark de crescimento (8×8, 16×16, 24×24, 64×64)

O benchmark “encaixa” o **mesmo** grid original no canto superior esquerdo e preenche o resto com ⚪️, aumentando o espaço livre (logo, aumentando o espaço de estados):

```bash
python solucao.py entrada.txt --benchmark
```

ou definindo tamanhos:

```bash
python solucao.py entrada.txt --benchmark 8 16 24 64
```

O programa imprime uma tabela:

```text
Tamanho  Algoritmo   Custo   Estados visitados
8x8      dijkstra    ...     ...
...
```

---

## 8) Exemplo rápido

Entrada (`entrada_test.txt`):

```text
🙎 ⚪️ ⚪️ ⚪️ 🟢
1️⃣ 🧱 🧱 ⚪️ ⚪️
⚪️ ⚪️ 🧱 ⚪️ ⚪️
⚪️ ⚪️ 🧱 ⚪️ ⚪️
⚪️ 8️⃣ ⚪️ ⚪️ 🟢
```

Executando:

```bash
python solucao.py entrada_test.txt --outdir out
```

Saída (custo/crescimento variam por instância, mas o formato é sempre o mesmo).

---

## 9) Diagrama de Fluxo da Modelagem
```flowchart TD
    A[Estado Inicial] --> B{Função Sucessora}
    B --> C[Novos Estados]
    C --> D{Função Objetivo}
    D -->|Sim| E[Estado Final]
    D -->|Não| B
```

---

## 10) Estudo de Caso – Crescimento do Problema

| Tamanho | Algoritmo   | Custo | Estados Visitados |
|---------|-------------|-------|-------------------|
| 8x8     | dijkstra    | 65    | 110037            |
| 8x8     | ganancioso  | 67    | 60                |
| 8x8     | a_estrela   | 65    | 1871              |
| 16x16   | dijkstra    | 65    | 844895            |
| 16x16   | ganancioso  | 67    | 66                |
| 16x16   | a_estrela   | 65    | 1908              |
| 24x24   | dijkstra    | 65    | 1565047           |
| 24x24   | ganancioso  | 67    | 66                |
| 24x24   | a_estrela   | 65    | 1908              |
| 64x64   | dijkstra    | 65    | 2110831           |
| 64x64   | ganancioso  | 67    | 66                |
| 64x64   | a_estrela   | 65    | 1908              |

---

## 11) Conclusões (resumo)

- **Dijkstra** é ótimo, mas visita muitos estados quando o grid cresce.
- **Greedy Best‑First** costuma ser rápido, mas pode ser subótimo (depende da instância).
- **A\*** com uma boa heurística reduz drasticamente o número de expansões mantendo a otimalidade.

---

## Arquivos

- `solucao.py` — implementação completa
- `README.md` — explicações pedidas no enunciado

## Grupo
- Larissa Nascimento Caetano
- Gabriel Lopes Peixoto