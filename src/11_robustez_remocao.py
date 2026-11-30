#Comparar tres formas de remoção de nós nas DUAS redes (ppgcc e completa):
  #1) Aleatória: média de várias execuções
  #2) Guiada por hub: remove sempre o nó de maior grau (recalculado)
  #3) Guiada por betweenness: remove sempre o nó de maior betweenness (recalculado)

#Para cada rede gera UMA imagem com as três curvas: eixo x: fração de nós removidos f e eixo y: tamanho do maior componente / N original  (S/N)

import os
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REDES = {
    "interna":  {"arquivo": "resultados/rede_interna.graphml",  "titulo": "Rede interna (PPGCC)",
                 "execucoes_aleatorias": 1000},
    "completa": {"arquivo": "resultados/rede_completa.graphml", "titulo": "Rede completa",
                 "execucoes_aleatorias": 100},
}
PASTA_SAIDA = "imagens/11_robustez_estrategias"
SEMENTE = 42
CORES = {"Aleatória": "#2E7D32", "Guiada por hub (grau)": "#1565C0",
         "Guiada por betweenness": "#C62828"}


# Curva S/N a partir de uma ordem de remoção
def curva_por_ordem(G, ordem):
    """Retorna array y[0..N]: y[i] = S/N após remover os i primeiros nós."""
    N = len(ordem)
    idx = {n: i for i, n in enumerate(G.nodes())}
    pai = list(range(len(idx)))
    tam = [1] * len(idx)
    ativo = [False] * len(idx)

    def achar(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    maior = 0
    y = np.zeros(N + 1)
    # com 0 nós restantes S = 0; vamos "devolvendo" os nós do último ao primeiro
    for i in range(N - 1, -1, -1):
        v = ordem[i]
        a = idx[v]
        ativo[a] = True
        maior = max(maior, 1)
        for w in G.neighbors(v):
            b = idx[w]
            if ativo[b]:
                ra, rb = achar(a), achar(b)
                if ra != rb:
                    if tam[ra] < tam[rb]:
                        ra, rb = rb, ra
                    pai[rb] = ra
                    tam[ra] += tam[rb]
                    maior = max(maior, tam[ra])
        y[i] = maior / N
    return y


# Ordens de remoção
def ordem_aleatoria(G, rng):
    nos = list(G.nodes())
    rng.shuffle(nos)
    return nos


def ordem_adaptativa(G, tipo, recalc_bet=1):
    #Remove sempre o nó mais central segundo po (grau ou betweenness)
    H = G.copy()
    ordem = []
    ranking = []
    while H.number_of_nodes() > 0:
        if tipo == "grau":
            escolhido = min(H.nodes(), key=lambda n: (-H.degree(n), str(n)))
        else:
            if not ranking:
                bc = nx.betweenness_centrality(H)
                ranking = sorted(H.nodes(), key=lambda n: (-bc[n], -H.degree(n), str(n)))
                ranking = ranking[:recalc_bet]
            escolhido = ranking.pop(0)
        ordem.append(escolhido)
        H.remove_node(escolhido)
    return ordem


def fracao_limiar(x, y, limiar):
    #Primeira fração removida f em que S/N < limiar (NaN se nunca)
    abaixo = np.where(y < limiar)[0]
    return float(x[abaixo[0]]) if len(abaixo) else np.nan


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    rng = np.random.default_rng(SEMENTE)
    resumo = []

    for chave, cfg in REDES.items():
        G = nx.read_graphml(cfg["arquivo"])
        N = G.number_of_nodes()
        x = np.arange(N + 1) / N
        recalc_bet = max(1, N // 100) if N > 200 else 1
        print(f"\n=== {cfg['titulo']}  (N={N}) ===")

        # 1) aleatória
        print(f"  aleatória: {cfg['execucoes_aleatorias']} execuções...")
        mat = np.array([curva_por_ordem(G, ordem_aleatoria(G, rng))
                        for _ in range(cfg["execucoes_aleatorias"])])
        y_rand, s_rand = mat.mean(axis=0), mat.std(axis=0)

        # 2) hub
        print("  guiada por hub...")
        y_hub = curva_por_ordem(G, ordem_adaptativa(G, "grau"))

        # 3) betweenness
        print(f"  guiada por betweenness (recalcula a cada {recalc_bet} nó(s))...")
        y_bet = curva_por_ordem(G, ordem_adaptativa(G, "betweenness", recalc_bet))

        curvas = {"Aleatória": y_rand, "Guiada por hub (grau)": y_hub,
                  "Guiada por betweenness": y_bet}

        #gera figuras
        fig, ax = plt.subplots(figsize=(11, 7.5), dpi=200)
        ax.fill_between(x, np.clip(y_rand - s_rand, 0, 1), np.clip(y_rand + s_rand, 0, 1),
                        color=CORES["Aleatória"], alpha=0.18, lw=0)
        for nome, y in curvas.items():
            R = float(np.sum((y[1:] + y[:-1]) / 2 * np.diff(x)))  # regra do trapézio
            ax.plot(x, y, lw=2.6, color=CORES[nome], label=f"{nome}   (R = {R:.3f})")
            resumo.append({
                "Rede": cfg["titulo"], "Estratégia": nome,
                "R (área sob S/N)": round(R, 4),
                "f em que S/N < 50%": round(fracao_limiar(x, y, 0.5), 3),
                "f em que S/N < 10%": round(fracao_limiar(x, y, 0.1), 3),
                "S/N com 10% removidos": round(float(np.interp(0.10, x, y)), 3),
                "S/N com 20% removidos": round(float(np.interp(0.20, x, y)), 3),
            })
        ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
        ax.set_xlabel("Fração de nós removidos  (f)", fontsize=13)
        ax.set_ylabel("Tamanho do maior componente  (S / N)", fontsize=13)
        ax.set_title(f"Robustez da {cfg['titulo'].lower()}: estratégias de remoção\n"
                     f"N = {N} nós", fontsize=15, fontweight="bold")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=12, loc="upper right", title="Estratégia (R = robustez)",
                  title_fontsize=12)
        plt.tight_layout()
        img = os.path.join(PASTA_SAIDA, f"robustez_estrategias_rede_{chave}.png")
        plt.savefig(img, bbox_inches="tight")
        plt.close()
        print(f"  imagem: {img}")

        pd.DataFrame({"f": x, "Aleatória (média)": y_rand, "Aleatória (desvio)": s_rand,
                      "Hub": y_hub, "Betweenness": y_bet}
                     ).to_csv(os.path.join(PASTA_SAIDA, f"curvas_{chave}.csv"),
                              index=False, encoding="utf-8-sig")

    df = pd.DataFrame(resumo)
    df.to_csv(os.path.join(PASTA_SAIDA, "resumo_robustez.csv"), index=False,
              encoding="utf-8-sig")
    print("\n" + df.to_string(index=False))


if __name__ == "__main__":
    main()