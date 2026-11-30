#Calcula a Detecção comunidades com o algoritmo de Louvain (maximiza a modularidade, usando o peso das arestas) e compara, lado a lado, com os laboratórios reais.

import os
from collections import Counter
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ARQUIVO = "resultados/rede_interna.graphml"
PASTA_SAIDA = "imagens/08_comunidades_interna"
SEMENTE = 42

# ---------------------------------------------------------------------------
# EDITE AQUI: laboratório real de cada docente (None = não informado)
# ---------------------------------------------------------------------------
LABORATORIOS = {
    "Alan Kardek Rêgo Segundo": "Indústria 4.0",
    "Rafael Alves Bonfim de Queiroz": "XR4Good",
    "Reinaldo Silva Fortes": "XR4Good",
    "Rodrigo César Pedrosa Silva": "Csi-Lab",
    "Carlos Henrique Gomes Ferreira": "Csi-Lab",
    "Fernanda Sumika Hojo de Souza": None,
    "Puca Huachi Vaz Penna": "GOAL",
    "Ivair Ramos Silva": "Csi-Lab",
    "Rodrigo Geraldo Ribeiro": "XR4Good",
    "Vander Luis de Souza Freitas": "Csi-Lab",
    "Valéria de Carvalho Santos": "Csi-Lab",
    "Pedro Henrique Lopes Silva": "Csi-Lab",
    "Eduardo José da Silva Luz": "Csi-Lab",
    "Ricardo Augusto Rabelo Oliveira": "iMobilis",
    "Guillermo Cámara Chávez": "LaPDI",
    "Luciano Perdigao Cota": "GOAL",
    "Daniel Ludovico Guidoni": None,
    "Gladston Juliano Prates Moreira": "Csi-Lab",
    "Marco Antonio Moreira de Carvalho": "GOAL",
    "Luiz Carlos Bambirra Torres": "Csi-Lab",
    "Saul Emanuel Delabrida Silva": "iMobilis",
    "Andrea Gomes Campos": "LaPDI",
    "Anderson Almeida Ferreira": "Gaid",
    "Tiago Garcia de Senna Carneiro": "TerraLab",
    "André Luiz Carvalho Ottoni": "MLBots",
    "Marcone Jamilson Freitas Souza": "GOAL",
    "Jadson Castro Gertrudes": "Csi-Lab",
}

PALETA = ["#1565C0", "#E64A19", "#2E7D32", "#F9A825", "#6A1B9A", "#00838F",
          "#AD1457", "#4E342E", "#558B2F", "#283593"]
CINZA = "#9E9E9E"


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


def layout_interna(G):
    pos = nx.spring_layout(G, k=1.1, weight=None, iterations=200, seed=SEMENTE)
    for idx, no in enumerate(nx.isolates(G)):
        pos[no] = np.array([1.0, 0.5 - idx * 0.35])
    return separar_nos_sobrepostos(pos, 0.24)


def ari(a, b):
    """Adjusted Rand Index sem depender do scikit-learn."""
    from math import comb
    n = len(a)
    tab = Counter(zip(a, b))
    soma_ij = sum(comb(v, 2) for v in tab.values())
    soma_a = sum(comb(v, 2) for v in Counter(a).values())
    soma_b = sum(comb(v, 2) for v in Counter(b).values())
    esperado = soma_a * soma_b / comb(n, 2)
    maximo = (soma_a + soma_b) / 2
    return (soma_ij - esperado) / (maximo - esperado) if maximo != esperado else 1.0


def desenhar(ax, G, pos, rotulos, cores, titulo, legenda):
    nx.draw_networkx_edges(G, pos, edge_color="black", width=1.2, alpha=0.6, ax=ax)
    nx.draw_networkx_nodes(G, pos, node_size=9000, node_color=cores,
                           edgecolors="black", linewidths=2.0, ax=ax)
    nx.draw_networkx_labels(G, pos, labels=rotulos, font_size=13,
                            font_weight="bold", font_color="white", ax=ax)
    ax.set_title(titulo, fontsize=22, fontweight="bold")
    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c,
                      markeredgecolor="black", markersize=18, label=l)
               for l, c in legenda.items()]
    ax.legend(handles=handles, loc="lower left", fontsize=14, frameon=True)
    ax.margins(0.12)
    ax.axis("off")


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    G = nx.read_graphml(ARQUIVO)
    nomes = {n: G.nodes[n]["nome"] for n in G.nodes()}
    rotulos = {n: abreviar_nome(nomes[n]) for n in G.nodes()}
    pos = layout_interna(G)

    # ---- comunidades detectadas (Louvain, ponderado) ----
    comunidades = nx.community.louvain_communities(G, weight="weight", seed=SEMENTE)
    comunidades = sorted(comunidades, key=lambda c: (-len(c), sorted(c)[0]))
    mod = nx.community.modularity(G, comunidades, weight="weight")
    cod_det = {}
    for i, com in enumerate(comunidades):
        for n in com:
            cod_det[n] = i
    # nós isolados (sem coautoria no PPGCC) -> cinza, não formam "comunidade"
    isolados = set(nx.isolates(G))
    leg_det, cor_det = {}, []
    for n in G.nodes():
        if n in isolados:
            cor_det.append(CINZA)
        else:
            cor_det.append(PALETA[cod_det[n] % len(PALETA)])
    for i, com in enumerate(comunidades):
        if len(com) == 1 and next(iter(com)) in isolados:
            continue
        leg_det[f"Comunidade {i + 1} ({len(com)} nós)"] = PALETA[i % len(PALETA)]
    if isolados:
        leg_det["Isolados (sem coautoria interna)"] = CINZA

    # ---- laboratórios reais ----
    labs = {n: LABORATORIOS.get(nomes[n]) for n in G.nodes()}
    siglas = sorted({l for l in labs.values() if l})
    cor_lab_map = {s: PALETA[i % len(PALETA)] for i, s in enumerate(siglas)}
    cor_real = [cor_lab_map.get(labs[n], CINZA) for n in G.nodes()]
    leg_real = {f"{s} ({sum(1 for v in labs.values() if v == s)})": c
                for s, c in cor_lab_map.items()}
    if any(v is None for v in labs.values()):
        leg_real["Não informado"] = CINZA
    informados = sum(1 for v in labs.values() if v)

    # ---- figura lado a lado ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(34, 15), dpi=200)
    desenhar(ax1, G, pos, rotulos, cor_real, "Laboratórios reais do PPGCC", leg_real)
    desenhar(ax2, G, pos, rotulos, cor_det,
             f"Comunidades detectadas (Louvain, modularidade = {mod:.3f})", leg_det)
    if informados == 0:
        ax1.text(0.5, 0.02, "Preencha o dicionário LABORATORIOS no script",
                 transform=ax1.transAxes, ha="center", fontsize=16, color="#C62828")
    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "comparacao_comunidades.png")
    plt.savefig(img, bbox_inches="tight")
    plt.close()

    # ---- tabela ----
    df = pd.DataFrame({
        "Pesquisador": [nomes[n] for n in G.nodes()],
        "Comunidade detectada": [("isolado" if n in isolados else cod_det[n] + 1)
                                 for n in G.nodes()],
        "Laboratório real": [labs[n] or "Não informado" for n in G.nodes()],
    }).sort_values(["Comunidade detectada", "Pesquisador"],
                   key=lambda s: s.astype(str)).reset_index(drop=True)
    csv = os.path.join(PASTA_SAIDA, "comunidades_detectadas.csv")
    df.to_csv(csv, index=False, encoding="utf-8-sig")

    print(f"Louvain: {len([c for c in comunidades if not (len(c)==1 and next(iter(c)) in isolados)])}"
          f" comunidades, modularidade = {mod:.3f}")
    for i, com in enumerate(comunidades):
        print(f"  Comunidade {i + 1}: " + "; ".join(sorted(nomes[n] for n in com)))
    if informados == len(labs):
        nos = list(G.nodes())
        print(f"\nARI (detectadas x laboratórios reais): "
              f"{ari([cod_det[n] for n in nos], [labs[n] for n in nos]):.3f}  (1 = idênticas)")
    else:
        print(f"\n[aviso] {len(labs) - informados} pesquisador(es) sem laboratório informado; "
              "ARI não calculado.")
    print(f"\nImagem: {img}\nTabela: {csv}")


if __name__ == "__main__":
    main()
