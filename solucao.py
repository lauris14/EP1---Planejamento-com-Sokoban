from __future__ import annotations
import argparse
import heapq
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

SETAS = {
    (-1, 0): "⬆️",
    (1, 0): "⬇️",
    (0, -1): "⬅️",
    (0, 1): "➡️",
}

def eh_agente(token: str) -> bool:
    return "🙎" in token

def eh_parede(token: str) -> bool:
    return token == "🧱"

def eh_alvo(token: str) -> bool:
    return token == "🟢"

def esta_vazio(token: str) -> bool:
    return token in ("⚪️", "⚪")

def box_weight(token: str) -> Optional[int]:
    if token and token[0].isdigit():
        peso = int(token[0])
        if 1 <= peso <= 9:
            return peso
    return None

def emoji_no_box(peso: int) -> str:
    mapeamento = {
        1: "1️⃣",
        2: "2️⃣",
        3: "3️⃣",
        4: "4️⃣",
        5: "5️⃣",
        6: "6️⃣",
        7: "7️⃣",
        8: "8️⃣",
        9: "9️⃣",
    }
    return mapeamento[peso]

def grades(caminho: Path) -> List[List[str]]:
    texto = caminho.read_text(encoding="utf-8")
    linhas: List[List[str]] = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        tokens = linha.split()
        linhas.append(tokens)
    if not linhas:
        raise ValueError("Erro no arquivo")
    largura = len(linhas[0])
    if any(len(l) != largura for l in linhas):
        raise ValueError("Grade com tamanho errado")
    return linhas

@dataclass(frozen=True, slots=True)
class Estado:
    agente: int  
    com_carga: int 
    boxes: Tuple[int, ...] 

class Problema:
    def __init__(self, grade: List[List[str]]):
        self.grade = grade
        self.n = len(grade)
        self.m = len(grade[0])
        self.tamanho = self.n * self.m

        self.paredes = [False] * self.tamanho
        self.alvos: List[int] = []

        posicao_agente: Optional[int] = None
        caixas_local: Dict[int, int] = {}  

        for r in range(self.n):
            for c in range(self.m):
                token = grade[r][c]
                indice = r * self.m + c
                if eh_parede(token):
                    self.paredes[indice] = True
                elif eh_alvo(token):
                    self.alvos.append(indice)
                elif eh_agente(token):
                    if posicao_agente is not None:
                        raise ValueError("Há mais de um agente na grade")
                    posicao_agente = indice
                else:
                    peso = box_weight(token) 
                    if peso is not None:
                        if peso in caixas_local:
                            raise ValueError(f"Box com peso {peso} repetido")
                        caixas_local[peso] = indice

        if posicao_agente is None:
            raise ValueError("Agente não encontrado")

        self.ids_boxes = sorted(caixas_local.keys())  
        self.pesos = [p for p in self.ids_boxes]
        self.k = len(self.ids_boxes)

        if len(self.alvos) != self.k:
            raise ValueError(
                f"Esperado 1 alvo 🟢 por box. Achei {len(self.alvos)} alvos e {self.k} boxes"
            )

        boxes_tupla = tuple(caixas_local[p] for p in self.ids_boxes)
        
        self.inicial = Estado(agente=posicao_agente, com_carga=-1, boxes=boxes_tupla)

        self._deslocamentos = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        self.conjunto_alvos = set(self.alvos)
    
    def pos_rc(self, indice: int) -> Tuple[int, int]:
        return divmod(indice, self.m)

    def dentro(self, r: int, c: int) -> bool:
        return 0 <= r < self.n and 0 <= c < self.m

    def dist_manhattan(self, a: int, b: int) -> int:
        ra, ca = self.pos_rc(a)
        rb, cb = self.pos_rc(b)
        return abs(ra - rb) + abs(ca - cb)

    def eh_objetivo(self, s: Estado) -> bool:
        if s.com_carga != -1:
            return False
        ocupadas = set(p for p in s.boxes if p != -1)
        if any(t not in ocupadas for t in self.alvos):
            return False
        return s.agente not in ocupadas

    def sucessores(self, s: Estado) -> Iterable[Tuple[Estado, int, Tuple[str, Optional[str], int]]]:
        posicao_para_box: Dict[int, int] = {}
        for i, p in enumerate(s.boxes):
            if p != -1:
                posicao_para_box[p] = i

        ar, ac = self.pos_rc(s.agente)

        if s.com_carga == -1:
            box_aqui = posicao_para_box.get(s.agente)
            if box_aqui is not None:
                novas_boxes = list(s.boxes)
                novas_boxes[box_aqui] = -1
                yield Estado(agente=s.agente, com_carga=box_aqui, boxes=tuple(novas_boxes)), 0, ("PEGAR", None, 0)

        if s.com_carga != -1:
            if s.agente not in posicao_para_box and not self.paredes[s.agente]:
                novas_boxes = list(s.boxes)
                novas_boxes[s.com_carga] = s.agente
                yield Estado(agente=s.agente, com_carga=-1, boxes=tuple(novas_boxes)), 0, ("SOLTAR", None, 0)

        for dr, dc in self._deslocamentos:
            nr, nc = ar + dr, ac + dc
            if not self.dentro(nr, nc):
                continue
            n_indice = nr * self.m + nc
            if self.paredes[n_indice]:
                continue
            if s.com_carga == -1:
                box_id = posicao_para_box.get(n_indice)
                if box_id is None:
                    custo_passo = 1
                    acao = ("MOVER", SETAS[(dr, dc)], 0)
                    yield Estado(agente=n_indice, com_carga=-1, boxes=s.boxes), custo_passo, acao
                else:
                    novas_boxes = list(s.boxes)
                    novas_boxes[box_id] = -1
                    custo_passo = 1  
                    acao = ("MOVER", SETAS[(dr, dc)], 0)
                    yield Estado(agente=n_indice, com_carga=box_id, boxes=tuple(novas_boxes)), custo_passo, acao
            else:
                if n_indice in posicao_para_box:
                    continue
                peso = self.pesos[s.com_carga]
                custo_passo = 1 + peso
                acao = ("MOVER", SETAS[(dr, dc)], peso)
                yield Estado(agente=n_indice, com_carga=s.com_carga, boxes=s.boxes), custo_passo, acao

    def heuristica(self, s: Estado) -> int:       
        ocupadas = set(p for p in s.boxes if p != -1)
        alvos_restantes = [t for t in self.alvos if t not in ocupadas]

        boxes_restantes: List[int] = []
        posicoes_boxes: List[int] = []
        pesos_boxes: List[int] = []

        for i, p in enumerate(s.boxes):
            if i == s.com_carga:
                boxes_restantes.append(i)
                posicoes_boxes.append(s.agente)
                pesos_boxes.append(self.pesos[i])
            else:
                if p == -1:
                    continue
                if p in self.conjunto_alvos:
                    continue
                boxes_restantes.append(i)
                posicoes_boxes.append(p)
                pesos_boxes.append(self.pesos[i])

        if not boxes_restantes:
            return 0

        r = len(boxes_restantes)
        if r != len(alvos_restantes):
            min_t = alvos_restantes[0]
            return min((1 + pesos_boxes[i]) * self.dist_manhattan(posicoes_boxes[i], min_t) for i in range(r))

        dp = [math.inf] * (1 << r)
        dp[0] = 0
        for mascara in range(1 << r):
            j = mascara.bit_count()
            if j >= r:
                continue
            base = dp[mascara]
            if base == math.inf:
                continue
            pos_box = posicoes_boxes[j]
            peso = pesos_boxes[j]
            for t_idx in range(r):
                if mascara & (1 << t_idx):
                    continue
                dist = self.dist_manhattan(pos_box, alvos_restantes[t_idx])
                custo = (1 + peso) * dist
                n_mascara = mascara | (1 << t_idx)
                if base + custo < dp[n_mascara]:
                    dp[n_mascara] = base + custo
        return int(dp[(1 << r) - 1])

    def renderizar(self, s: Estado) -> List[List[str]]:
        saida = [["⚪️" for _ in range(self.m)] for _ in range(self.n)]
        for indice, eh_parede in enumerate(self.paredes):
            if eh_parede:
                r, c = self.pos_rc(indice)
                saida[r][c] = "🧱"
        for t in self.alvos:
            r, c = self.pos_rc(t)
            saida[r][c] = "🟢"

        for i, p in enumerate(s.boxes):
            if p == -1:
                continue
            r, c = self.pos_rc(p)
            saida[r][c] = emoji_no_box(self.pesos[i])

        ar, ac = self.pos_rc(s.agente)
        saida[ar][ac] = "🙎"
        return saida

def reconstruir_caminho(
    veio_de: Dict[Estado, Tuple[Estado, Tuple[str, Optional[str], int]]],
    objetivo: Estado,
) -> List[Tuple[str, Optional[str], int]]:
    acoes: List[Tuple[str, Optional[str], int]] = []
    atual = objetivo
    while atual in veio_de:
        anterior, acao = veio_de[atual]
        acoes.append(acao)
        atual = anterior
    acoes.reverse()
    return acoes

def buscar(problema: Problema, algoritmo: str) -> Tuple[Optional[Estado], Dict[Estado, Tuple[Estado, Tuple[str, Optional[str], int]]], int, int]:
    inicio = problema.inicial
    h0 = problema.heuristica(inicio)

    def prioridade(g: int, h: int) -> int:
        if algoritmo == "dijkstra":
            return g
        if algoritmo == "a_estrela":
            return g + h
        if algoritmo == "ganancioso":
            return h
        raise ValueError(f"Algoritmo desconhecido: {algoritmo}")

    fila_prioridade: List[Tuple[int, int, int, Estado]] = [] 
    desempate = 0

    melhor_g: Dict[Estado, int] = {inicio: 0}
    veio_de: Dict[Estado, Tuple[Estado, Tuple[str, Optional[str], int]]] = {}

    heapq.heappush(fila_prioridade, (prioridade(0, h0), desempate, 0, inicio))
    desempate += 1

    visitados = 0
    while fila_prioridade:
        pr, _, g, s = heapq.heappop(fila_prioridade)
        if melhor_g.get(s, math.inf) != g:
            continue
        visitados += 1

        if problema.eh_objetivo(s):
            return s, veio_de, visitados, g

        for ns, custo_passo, acao in problema.sucessores(s):
            ng = g + custo_passo
            if ng < melhor_g.get(ns, math.inf):
                melhor_g[ns] = ng
                veio_de[ns] = (s, acao)
                nh = problema.heuristica(ns)
                heapq.heappush(fila_prioridade, (prioridade(ng, nh), desempate, ng, ns))
                desempate += 1

    return None, veio_de, visitados, math.inf

def escrever_saida(caminho: Path, problema: Problema, objetivo: Optional[Estado], veio_de, visitados: int, custo_total: int) -> None:
    linhas: List[str] = []
    if objetivo is None:
        linhas.append("SEM SOLUÇÃO")
        linhas.append(f"Estados visitados: {visitados}")
        caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
        return

    acoes = reconstruir_caminho(veio_de, objetivo)
    movimentos = [a[1] for a in acoes if a[0] == "MOVER" and a[1] is not None]
    peso_extra = sum(a[2] for a in acoes if a[0] == "MOVER")

    linhas.append("Estado final")
    renderizado = problema.renderizar(objetivo)
    for r in renderizado:
        linhas.append(" ".join(r))
    linhas.append("Movimentos")
    linhas.append("".join(movimentos))
    linhas.append("Quantidades de movimentos")
    linhas.append(str(len(movimentos)))

    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")

def visualizacao(problema: Problema, objetivo: Estado, veio_de) -> None:
    acoes = reconstruir_caminho(veio_de, objetivo)
    estados: List[Estado] = [problema.inicial]
    atual = problema.inicial
    for acao in acoes:
        for ns, _, a in problema.sucessores(atual):
            if a == acao:
                estados.append(ns)
                atual = ns
                break
        else:
            break

    for i, s in enumerate(estados):
        print(f"\n--- Passo {i}/{len(estados)-1} ---")
        for linha in problema.renderizar(s):
            print(" ".join(linha))
        if i < len(acoes):
            print("Ação:", acoes[i])

def colocar_grade(base: List[List[str]], nova_altura: int, nova_largura: int) -> List[List[str]]:
    """Colocar a grade base no canto superior-esquerdo e preenche o resto com vazio."""
    saida = [["⚪️" for _ in range(nova_largura)] for _ in range(nova_altura)]
    n0, m0 = len(base), len(base[0])
    if n0 > nova_altura or m0 > nova_largura:
        raise ValueError("Tamanho novo deve ser >= tamanho da grade original.")
    for r in range(n0):
        for c in range(m0):
            saida[r][c] = base[r][c]
    return saida

def executar_tudo(problema: Problema, dir_saida: Path, deve_visualizacao: bool = False) -> None:
    mapeamento = {
        "dijkstra": "dijkstra.txt",
        "ganancioso": "ganancioso.txt",
        "a_estrela": "a_estrela.txt",
    }
    for algoritmo, nome_arq in mapeamento.items():
        objetivo, veio_de, visitados, custo = buscar(problema, algoritmo)
        escrever_saida(dir_saida / nome_arq, problema, objetivo, veio_de, visitados, custo)
        if objetivo is None:
            print(f"[{algoritmo}] sem solução | estados visitados={visitados}")
        else:
            print(f"[{algoritmo}] custo_total={custo} | estados_visitados={visitados} | arquivo={nome_arq}")
            if deve_visualizacao:
                visualizacao(problema, objetivo, veio_de)

def executar_benchmark(grade_base: List[List[str]], tamanhos: Sequence[int]) -> None:
    print("\nBenchmark (colocando a mesma grade em tamanhos maiores)")
    print("Tamanho\tAlgoritmo\tCusto\tEstados visitados")
    for tam in tamanhos:
        grade = colocar_grade(grade_base, tam, tam)
        prob = Problema(grade)
        for algoritmo in ("dijkstra", "ganancioso", "a_estrela"):
            objetivo, _, visitados, custo = buscar(prob, algoritmo)
            custo_str = "inf" if objetivo is None else str(custo)
            print(f"{tam}x{tam}\t{algoritmo}\t{custo_str}\t{visitados}")

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EP - Sokoban Ponderado (Dijkstra, Ganancioso, A*)")
    ap.add_argument("entrada", type=Path, help="arquivo de entrada (ex: entrada.txt)")
    ap.add_argument("--dir_saida", type=Path, default=Path("."), help="diretório de saída (default: .)")
    ap.add_argument("--visualizacao", action="store_true", help="imprime os estados do caminho no terminal")
    ap.add_argument(
        "--benchmark",
        nargs="*",
        type=int,
        help="roda benchmark em tamanhos NxN (default: 8 16 24 64)",
    )
    args = ap.parse_args(argv)

    grade = grades(args.entrada)

    if args.benchmark is not None:
        tamanhos = args.benchmark if args.benchmark else [8, 16, 24, 64]
        executar_benchmark(grade, tamanhos)
        return 0

    problema = Problema(grade)
    args.dir_saida.mkdir(parents=True, exist_ok=True)
    executar_tudo(problema, args.dir_saida, deve_visualizacao=args.visualizacao)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())