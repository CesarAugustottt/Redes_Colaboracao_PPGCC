
#Calculo do Betweenness: fração dos caminhos mínimos que passam por cada nó (quem mais atua como "ponte"). Ordenado do maior para o menor.
  #Betweenness           -> b_i = Σ σ_vw(i)/σ_vw
  #Betweenness normalizado -> dividido por (N-1)(N-2)/2, vai de 0 a 1

import os
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARQUIVO = "resultados/rede_interna.graphml"
ARQUIVO2 = "resultados/rede_completa.graphml"
PASTA_SAIDA = "imagens/04_betweenness"


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    G = nx.read_graphml(ARQUIVO)

    bruto = nx.betweenness_centrality(G, normalized=False)
    norm = nx.betweenness_centrality(G, normalized=True)

    df = pd.DataFrame({
        "Pesquisador": [G.nodes[n]["nome"] for n in G.nodes()],
        "Betweenness": [round(bruto[n], 3) for n in G.nodes()],
        "Betweenness normalizado": [round(norm[n], 4) for n in G.nodes()],
    }).sort_values("Betweenness", ascending=False).reset_index(drop=True)
    df.index += 1

    csv = os.path.join(PASTA_SAIDA, "betweenness_rede_interna.csv")
    df.to_csv(csv, index_label="Posição", encoding="utf-8-sig")
    print(df.to_string())
    print(f"\nPonte principal: {df.iloc[0]['Pesquisador']}")

    # gráfico de barras de apoio
    top = df[df["Betweenness"] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.4 * len(top) + 2), dpi=200)
    ax.barh(top["Pesquisador"], top["Betweenness"], color="#1565C0")
    ax.set_xlabel("Betweenness")
    ax.set_title("Pesquisadores que mais atuam como pontes (rede interna)",
                 fontweight="bold")
    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "betweenness_rede_interna.png")
    plt.savefig(img, bbox_inches="tight")
    plt.close()
    print(f"Tabela: {csv}\nImagem: {img}")

def completo():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    G = nx.read_graphml(ARQUIVO2)

    bruto = nx.betweenness_centrality(G, normalized=False)
    norm = nx.betweenness_centrality(G, normalized=True)

    df = pd.DataFrame({
        "Pesquisador": [G.nodes[n]["nome"] for n in G.nodes()],
        "Betweenness": [round(bruto[n], 3) for n in G.nodes()],
        "Betweenness normalizado": [round(norm[n], 4) for n in G.nodes()],
    }).sort_values("Betweenness", ascending=False).reset_index(drop=True)
    df.index += 1

    csv = os.path.join(PASTA_SAIDA, "betweenness_rede_completa.csv")
    df.to_csv(csv, index_label="Posição", encoding="utf-8-sig")
    print(df.to_string())
    print(f"\nPonte principal: {df.iloc[0]['Pesquisador']}")

    # gráfico de barras de apoio
    top = df[df["Betweenness"] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.4 * len(top) + 2), dpi=200)
    ax.barh(top["Pesquisador"], top["Betweenness"], color="#1565C0")
    ax.set_xlabel("Betweenness")
    ax.set_title("Pesquisadores que mais atuam como pontes (rede interna)",
                 fontweight="bold")
    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "betweenness_rede_completa.png")
    plt.savefig(img, bbox_inches="tight")
    plt.close()
    print(f"Tabela: {csv}\nImagem: {img}")


if __name__ == "__main__":
    main()
    completo()
