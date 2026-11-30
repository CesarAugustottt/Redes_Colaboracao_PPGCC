#Calcula a robustez remove os hubs, um a um (cumulativamente), na ordem da tabela gerada pelo script 01, e mostra o que acontece com a rede.
#Mostrar imagens geradas apos cada remoção.

import os
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ARQUIVO = "resultados/rede_interna.graphml"
TABELA_HUBS = "imagens/01_hubs/hubs_rede_interna.csv"
PASTA_SAIDA = "imagens/10_robustez"
SEMENTE = 42

AZUL, LARANJA, CINZA = "#1565C0", "#EF6C00", "#BDBDBD"


def abreviar_nome(nome_completo):
    partes = nome_completo.strip().split()
    if len(partes) <= 1:
        return nome_completo
    prep = {"de", "da", "do", "dos", "das", "e"}
    iniciais = [p[0].upper() + "." for p in partes[1:] if p.lower() not in prep]
    return partes[0] + "\n" + " ".join(iniciais) if iniciais else partes[0]


def separar_nos_sobrepostos(pos, distancia_minima=0.24, iteracoes=100):
    nos = list(pos.keys())
    for _ in range(iteracoes):
        moveu = False
        for i in range(len(nos)):
            for j in range(i + 1, len(nos)):
                u, v = nos[i], nos[j]
                delta = pos[u] - pos[v]
                dist = np.linalg.norm(delta)
                if dist < distancia_minima:
                    moveu = True
                    if dist == 0:
                        direcao = np.random.rand(2) - 0.5
                        direcao /= np.linalg.norm(direcao)
                    else:
                        direcao = delta / dist
                    empurrao = (distancia_minima - dist) * 0.55
                    pos[u] += direcao * empurrao
                    pos[v] -= direcao * empurrao
        if not moveu:
            break
    return pos


def metricas(H, n_original):
    """Métricas da rede restante H."""
    comps = sorted(nx.connected_components(H), key=len, reverse=True)
    gigante = H.subgraph(comps[0]) if comps else H
    dist = nx.average_shortest_path_length(gigante) if len(gigante) > 1 else 0.0
    return {
        "Nós restantes": H.number_of_nodes(),
        "Arestas": H.number_of_edges(),
        "Nº de componentes": len(comps),
        "Maior componente": len(gigante),
        "Maior componente (% do original)": round(100 * len(gigante) / n_original, 1),
        "Distância média (maior comp.)": round(dist, 3),
        "Eficiência global": round(nx.global_efficiency(H), 4),
    }, comps


def desenhar(G, H, removidos, pos, rotulos, nomes, comps, met, passo, caminho):
    fig, ax = plt.subplots(figsize=(18, 14), dpi=200)
    gigante = comps[0] if comps else set()

    # arestas da rede restante
    nx.draw_networkx_edges(H, pos, edge_color="black", width=1.4, alpha=0.7, ax=ax)

    # nós removidos: círculo tracejado cinza, sem arestas
    if removidos:
        xs = [pos[n][0] for n in removidos]
        ys = [pos[n][1] for n in removidos]
        ax.scatter(xs, ys, s=12000, facecolors="none", edgecolors="#9E9E9E",
                   linewidths=2.5, linestyles="--", zorder=1)
        for n in removidos:
            ax.text(pos[n][0], pos[n][1], "✕\n" + rotulos[n], ha="center", va="center",
                    fontsize=13, color="#757575", fontweight="bold", zorder=2)

    restantes = list(H.nodes())
    cores = [AZUL if n in gigante else LARANJA for n in restantes]
    nx.draw_networkx_nodes(H, pos, nodelist=restantes, node_size=12000,
                           node_color=cores, edgecolors="black", linewidths=2.2, ax=ax)
    nx.draw_networkx_labels(H, pos, labels={n: rotulos[n] for n in restantes},
                            font_size=16, font_weight="bold", font_color="white", ax=ax)

    if passo == 0:
        titulo = "Rede interna original"
    else:
        titulo = f"Passo {passo}: removido(s) → " + ", ".join(
            nomes[n] for n in removidos)
    sub = (f"{met['Nº de componentes']} componente(s)  |  maior componente: "
           f"{met['Maior componente']} nós ({met['Maior componente (% do original)']}% do original)  |  "
           f"distância média: {met['Distância média (maior comp.)']}  |  "
           f"eficiência global: {met['Eficiência global']}")
    ax.set_title(titulo + "\n" + sub, fontsize=17, fontweight="bold")

    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=AZUL,
               markeredgecolor="black", markersize=18, label="Maior componente"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=LARANJA,
               markeredgecolor="black", markersize=18, label="Desconectados do maior componente"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="none",
               markeredgecolor="#9E9E9E", markersize=18, label="Hub removido"),
    ]
    ax.legend(handles=handles, loc="lower left", fontsize=14)
    ax.margins(0.12)
    ax.axis("off")
    plt.savefig(caminho, bbox_inches="tight")
    plt.close(fig)


def main():
    if not os.path.exists(TABELA_HUBS):
        raise SystemExit(f"Tabela de hubs não encontrada: {TABELA_HUBS}\n"
                         "Rode antes:  python3 01_hubs.py")
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    G = nx.read_graphml(ARQUIVO)
    nomes = {n: G.nodes[n]["nome"] for n in G.nodes()}
    id_por_nome = {v: k for k, v in nomes.items()}
    rotulos = {n: abreviar_nome(nomes[n]) for n in G.nodes()}

    # layout fixo (o mesmo da rede original) para comparar os passos
    pos = nx.spring_layout(G, k=1.1, weight=None, iterations=200, seed=SEMENTE)
    for idx, no in enumerate(nx.isolates(G)):
        pos[no] = np.array([1.0, 0.5 - idx * 0.35])
    pos = separar_nos_sobrepostos(pos, 0.24)

    # hubs lidos da tabela do script 01 (já ordenados do mais para o menos hub)
    tab = pd.read_csv(TABELA_HUBS, encoding="utf-8-sig")
    hubs = tab[tab["É hub?"] == "Sim"]["Pesquisador"].tolist()
    if not hubs:
        raise SystemExit("A tabela não contém nenhum hub.")
    print(f"Hubs (ordem de remoção): {hubs}\n")

    linhas = []
    removidos = []
    n0 = G.number_of_nodes()
    for passo in range(len(hubs) + 1):
        if passo > 0:
            removidos.append(id_por_nome[hubs[passo - 1]])
        H = G.copy()
        H.remove_nodes_from(removidos)
        met, comps = metricas(H, n0)
        arq = os.path.join(PASTA_SAIDA, f"passo_{passo}_"
                           + ("original" if passo == 0 else f"sem_{passo}_hub(s)") + ".png")
        desenhar(G, H, list(removidos), pos, rotulos, nomes, comps, met, passo, arq)
        linhas.append({"Passo": passo,
                       "Removido neste passo": "-" if passo == 0 else hubs[passo - 1],
                       **met})
        print(f"[ok] {arq}")

    df = pd.DataFrame(linhas)
    csv = os.path.join(PASTA_SAIDA, "robustez_resumo.csv")
    df.to_csv(csv, index=False, encoding="utf-8-sig")
    print("\n" + df.to_string(index=False))

    # gráfico da evolução
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5), dpi=200)
    a1.plot(df["Passo"], df["Maior componente (% do original)"], "o-", color=AZUL, lw=2)
    a1.set_xlabel("Hubs removidos"); a1.set_ylabel("Maior componente (% do original)")
    a1.set_title("Fragmentação da rede", fontweight="bold"); a1.grid(alpha=0.3)
    a2.plot(df["Passo"], df["Eficiência global"], "o-", color="#C62828", lw=2)
    a2.set_xlabel("Hubs removidos"); a2.set_ylabel("Eficiência global")
    a2.set_title("Eficiência de comunicação", fontweight="bold"); a2.grid(alpha=0.3)
    for a in (a1, a2):
        a.set_xticks(df["Passo"])
    plt.tight_layout()
    g = os.path.join(PASTA_SAIDA, "evolucao_metricas.png")
    plt.savefig(g, bbox_inches="tight")
    plt.close()
    print(f"\nResumo: {csv}\nGráfico: {g}")


if __name__ == "__main__":
    main()
