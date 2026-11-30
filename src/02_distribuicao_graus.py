#calcular a  distribuição de graus e metricas base

import os
from collections import Counter
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REDES = {
    "Rede interna (PPGCC)": "resultados/rede_interna.graphml",
    "Rede completa":        "resultados/rede_completa.graphml",
}
PASTA_SAIDA = "imagens/02_distribuicao_graus"
COR = {"Rede interna (PPGCC)": "#1565C0", "Rede completa": "#E64A19"}


def metricas(G):
    k = np.array([d for _, d in G.degree()], dtype=float)
    media = k.mean()
    return {
        "Nº de nós": G.number_of_nodes(),
        "Nº de arestas": G.number_of_edges(),
        "Grau médio <k>": round(media, 3),
        "Grau máximo": int(k.max()),
        "Coeficiente de clusterização médio": round(nx.average_clustering(G), 4),
        "Heterogeneidade κ = <k²>/<k>²": round((k ** 2).mean() / media ** 2, 3),
    }


def distribuicao(G):
    graus = [d for _, d in G.degree()]
    cont = Counter(graus)
    n = len(graus)
    ks = np.array(sorted(cont))
    pk = np.array([cont[k] / n for k in ks])
    return ks, pk


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    linhas = {}
    fig, eixos = plt.subplots(2, 2, figsize=(14, 10), dpi=200)

    for col, (nome, caminho) in enumerate(REDES.items()):
        G = nx.read_graphml(caminho)
        linhas[nome] = metricas(G)
        ks, pk = distribuicao(G)
        cor = COR[nome]

        ax = eixos[0, col]
        ax.bar(ks, pk, color=cor, edgecolor="white", width=0.85)
        ax.set_title(f"{nome}\nDistribuição de graus (linear)", fontsize=12, fontweight="bold")
        ax.set_xlabel("grau k"); ax.set_ylabel("p$_k$")
        ax.axvline(np.mean([d for _, d in G.degree()]), color="black", ls="--", lw=1,
                   label="<k>")
        ax.legend()

        ax = eixos[1, col]
        mask = ks > 0
        ax.loglog(ks[mask], pk[mask], "o", color=cor, alpha=0.8)
        ax.set_title("Distribuição de graus (log-log)", fontsize=12, fontweight="bold")
        ax.set_xlabel("log k"); ax.set_ylabel("log p$_k$")
        ax.grid(True, which="both", alpha=0.25)
        m = linhas[nome]
        ax.text(0.97, 0.95,
                f"N={m['Nº de nós']}  L={m['Nº de arestas']}\n"
                f"<k>={m['Grau médio <k>']}\nκ={m['Heterogeneidade κ = <k²>/<k>²']}",
                transform=ax.transAxes, ha="right", va="top", fontsize=10,
                bbox=dict(boxstyle="round", fc="white", ec="gray"))

    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "distribuicao_de_graus.png")
    plt.savefig(img, bbox_inches="tight")
    plt.close()

    df = pd.DataFrame(linhas).T
    df.index.name = "Rede"
    csv = os.path.join(PASTA_SAIDA, "metricas_das_redes.csv")
    df.to_csv(csv, encoding="utf-8-sig")

    print(df.T.to_string())
    print(f"\nImagem: {img}\nTabela: {csv}")


if __name__ == "__main__":
    main()
