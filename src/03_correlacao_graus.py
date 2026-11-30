
#Calcula a Correlação de graus das duas redes.

#Calcula k_nn(k) = grau médio dos vizinhos dos nós de grau k, ajusta k_nn(k) ~ a·k^μ e o coeficiente de correlação de graus r .
  #μ > 0 / r > 0 -> assortativa    (hubs ligam-se a hubs)
  #μ < 0 / r < 0 -> disassortativa (hubs ligam-se a nós de grau baixo)
  #próximo de 0  -> neutra

import os
from collections import defaultdict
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
PASTA_SAIDA = "imagens/03_correlacao_graus"
LIMIAR_NEUTRO = 0.05   # |r| abaixo disso é tratado como neutro


def knn_por_grau(G):
    #Média de k_nn(i) entre os nós de grau k (ignora nós isolados)
    knn_i = nx.average_neighbor_degree(G)
    grupos = defaultdict(list)
    for no, k in G.degree():
        if k > 0:
            grupos[k].append(knn_i[no])
    ks = np.array(sorted(grupos))
    knn = np.array([np.mean(grupos[k]) for k in ks])
    return ks, knn


def classificar(r):
    if r > LIMIAR_NEUTRO:
        return "ASSORTATIVA"
    if r < -LIMIAR_NEUTRO:
        return "DISASSORTATIVA"
    return "NEUTRA"


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    fig, eixos = plt.subplots(1, 2, figsize=(15, 6.5), dpi=200)
    resumo = []

    for ax, (nome, caminho) in zip(eixos, REDES.items()):
        G = nx.read_graphml(caminho)
        k = np.array([d for _, d in G.degree()], dtype=float)
        previsao_neutra = (k ** 2).mean() / k.mean() #<k²>/k
        r = nx.degree_assortativity_coefficient(G)
        ks, knn = knn_por_grau(G)

        # ajuste de lei de potência em log-log (precisa de >= 2 valores de k)
        mu = a = np.nan
        if len(ks) >= 2:
            mu, log_a = np.polyfit(np.log10(ks), np.log10(knn), 1)
            a = 10 ** log_a

        tipo = classificar(r)
        cor_tipo = {"ASSORTATIVA": "#2E7D32", "DISASSORTATIVA": "#C62828",
                    "NEUTRA": "#616161"}[tipo]

        ax.scatter(ks, knn, s=60, color="#1565C0", edgecolor="white", zorder=3,
                   label="$k_{nn}(k)$ observado")
        ax.axhline(previsao_neutra, color="black", ls="--", lw=1.3,
                   label=f"previsão neutra <k²>/<k> = {previsao_neutra:.1f}")
        if not np.isnan(mu):
            xs = np.linspace(ks.min(), ks.max(), 100)
            ax.plot(xs, a * xs ** mu, color="#00C853", ls=":", lw=2.5,
                    label=f"ajuste  ~ k$^{{{mu:.2f}}}$")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlabel("k"); ax.set_ylabel("$k_{nn}(k)$")
        ax.set_title(nome, fontsize=13, fontweight="bold")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(loc="lower left", fontsize=9)
        ax.text(0.97, 0.97, f"{tipo}\nr = {r:.3f}   μ = {mu:.2f}",
                transform=ax.transAxes, ha="right", va="top", fontsize=13,
                fontweight="bold", color=cor_tipo,
                bbox=dict(boxstyle="round", fc="white", ec=cor_tipo, lw=2))

        resumo.append({"Rede": nome, "r (Pearson)": round(r, 4),
                       "μ (k_nn ~ k^μ)": round(mu, 4), "Classificação": tipo})

    fig.suptitle("Correlação de graus: $k_{nn}$ em função de k", fontsize=15,
                 fontweight="bold")
    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "knn_vs_k.png")
    plt.savefig(img, bbox_inches="tight")
    plt.close()

    df = pd.DataFrame(resumo)
    df.to_csv(os.path.join(PASTA_SAIDA, "resumo_assortatividade.csv"),
              index=False, encoding="utf-8-sig")
    print(df.to_string(index=False))
    print(f"\nImagem: {img}")


if __name__ == "__main__":
    main()
