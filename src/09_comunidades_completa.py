#Detectar comunidade da rede completa

import os
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ARQUIVO = "resultados/rede_completa.graphml"
PASTA_SAIDA = "imagens/09_comunidades_completa"
SEMENTE = 42
N_MAIORES_COLORIDAS = 12   # as maiores comunidades sempre recebem cor própria;
# comunidades com docente do PPGCC também recebem; as demais ficam cinza

PALETA = ["#1565C0", "#E64A19", "#2E7D32", "#F9A825", "#6A1B9A", "#00838F",
          "#AD1457", "#4E342E", "#558B2F", "#283593", "#FF6F00", "#00695C",
          "#D81B60", "#5D4037", "#7CB342", "#0288D1", "#8E24AA", "#F4511E",
          "#3949AB", "#C0CA33", "#6D4C41", "#039BE5", "#FB8C00", "#43A047",
          "#546E7A"]
CINZA = "#BDBDBD"


def eh_ppgcc(v):
    return v is True or str(v).lower() == "true"


def abreviar_nome(nome_completo):
    partes = nome_completo.strip().split()
    if len(partes) <= 1:
        return nome_completo
    prep = {"de", "da", "do", "dos", "das", "e"}
    iniciais = [p[0].upper() + "." for p in partes[1:] if p.lower() not in prep]
    return partes[0] + "\n" + " ".join(iniciais) if iniciais else partes[0]


def layout_forca_numpy(G, iteracoes=100, semente=42, pesos_com=None):
    """Fruchterman-Reingold só com NumPy (evita erro de scipy.sparse).
    Se 'pesos_com' (dict nó->comunidade) for dado, arestas dentro da mesma
    comunidade atraem mais, o que deixa os grupos visualmente separados."""
    np.random.seed(semente)
    nos = list(G.nodes())
    n = len(nos)
    idx = {no: i for i, no in enumerate(nos)}
    pos = np.random.uniform(-1.0, 1.0, size=(n, 2))
    k = 1.2 / np.sqrt(max(n, 1))
    temperatura = 0.25

    arestas = []
    for u, v in G.edges():
        if u != v:
            fator = 1.0
            if pesos_com is not None:
                fator = 2.5 if pesos_com[u] == pesos_com[v] else 0.4
            arestas.append((idx[u], idx[v], fator))

    for _ in range(iteracoes):
        delta = pos[:, np.newaxis, :] - pos[np.newaxis, :, :]
        dist = np.linalg.norm(delta, axis=2)
        np.fill_diagonal(dist, np.inf)
        dist = np.maximum(dist, 0.01)
        forca_rep = (k ** 2) / (dist ** 2)
        deslocamento = np.sum(delta * forca_rep[:, :, np.newaxis], axis=1)

        for i, j, f in arestas:
            diff = pos[i] - pos[j]
            d = max(np.linalg.norm(diff), 0.01)
            atracao = (diff / d) * ((d ** 2) / k) * 0.15 * f
            deslocamento[i] -= atracao
            deslocamento[j] += atracao

        norma = np.maximum(np.linalg.norm(deslocamento, axis=1, keepdims=True), 0.01)
        pos += (deslocamento / norma) * np.minimum(norma, temperatura)
        temperatura *= 0.96
    return {nos[i]: pos[i] for i in range(n)}


def separar_nos(pos, nos, distancia_minima=0.20, iteracoes=100):
    for _ in range(iteracoes):
        moveu = False
        for i in range(len(nos)):
            for j in range(i + 1, len(nos)):
                u, v = nos[i], nos[j]
                delta = pos[u] - pos[v]
                dist = np.linalg.norm(delta)
                if dist < distancia_minima:
                    moveu = True
                    direcao = delta / max(dist, 0.001)
                    empurrao = (distancia_minima - dist) * 0.55
                    pos[u] += direcao * empurrao
                    pos[v] -= direcao * empurrao
        if not moveu:
            break
    return pos


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    G = nx.read_graphml(ARQUIVO)

    comunidades = nx.community.louvain_communities(G, weight="weight", seed=SEMENTE)
    comunidades = sorted(comunidades, key=lambda c: (-len(c), sorted(c)[0]))
    mod = nx.community.modularity(G, comunidades, weight="weight")
    cod = {n: i for i, c in enumerate(comunidades) for n in c}
    print(f"Louvain: {len(comunidades)} comunidades, modularidade = {mod:.3f}")

    ppgcc = [n for n, a in G.nodes(data=True) if eh_ppgcc(a.get("ppgcc"))]
    externos = [n for n in G.nodes() if n not in set(ppgcc)]

    ppgcc_set = set(ppgcc)
    coloridas = [i for i, c in enumerate(comunidades)
                 if i < N_MAIORES_COLORIDAS or (c & ppgcc_set)]
    cor_com = {i: PALETA[j % len(PALETA)] for j, i in enumerate(coloridas)}

    def cor(n):
        return cor_com.get(cod[n], CINZA)

    # ---- tabelas ----
    linhas = []
    for i, c in enumerate(comunidades):
        membros = sorted(G.nodes[n]["nome"] for n in c if n in set(ppgcc))
        linhas.append({"Comunidade": i + 1, "Nº de nós": len(c),
                       "Nº de docentes PPGCC": len(membros),
                       "Docentes PPGCC": "; ".join(membros)})
    resumo = pd.DataFrame(linhas)
    resumo.to_csv(os.path.join(PASTA_SAIDA, "comunidades_resumo.csv"),
                  index=False, encoding="utf-8-sig")
    pd.DataFrame({"ID": list(G.nodes()),
                  "Pesquisador": [G.nodes[n]["nome"] for n in G.nodes()],
                  "Comunidade": [cod[n] + 1 for n in G.nodes()],
                  "Categoria": [G.nodes[n]["categoria"] for n in G.nodes()]}
                 ).to_csv(os.path.join(PASTA_SAIDA, "comunidades_nos.csv"),
                          index=False, encoding="utf-8-sig")
    print(resumo.head(15).to_string(index=False))

    # ---- layout e figura ----
    pos = layout_forca_numpy(G, iteracoes=100, semente=SEMENTE, pesos_com=cod)
    pos = separar_nos(pos, ppgcc, 0.20)

    fig, ax = plt.subplots(figsize=(22, 18), dpi=300)
    # arestas internas à comunidade com a cor dela; entre comunidades em cinza
    intra = [(u, v) for u, v in G.edges() if cod[u] == cod[v]]
    inter = [(u, v) for u, v in G.edges() if cod[u] != cod[v]]
    nx.draw_networkx_edges(G, pos, edgelist=inter, edge_color="#B0BEC5",
                           width=0.3, alpha=0.2, ax=ax)
    nx.draw_networkx_edges(G, pos, edgelist=intra,
                           edge_color=[cor(u) for u, _ in intra],
                           width=0.5, alpha=0.35, ax=ax)
    nx.draw_networkx_nodes(G, pos, nodelist=externos, node_size=45,
                           node_color=[cor(n) for n in externos], alpha=0.85, ax=ax)
    nx.draw_networkx_nodes(G, pos, nodelist=ppgcc, node_size=2600,
                           node_color=[cor(n) for n in ppgcc], edgecolors="black",
                           linewidths=2.2, ax=ax)
    nx.draw_networkx_labels(G, pos, labels={n: abreviar_nome(G.nodes[n]["nome"]) for n in ppgcc},
                            font_size=7.5, font_weight="bold", font_color="white", ax=ax)

    handles = []
    for i in coloridas:
        handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=cor_com[i],
                              markersize=16,
                              label=f"Comunidade {i + 1} ({len(comunidades[i])} nós)"))
    restantes = [i for i in range(len(comunidades)) if i not in cor_com]
    if restantes:
        resto = sum(len(comunidades[i]) for i in restantes)
        handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=CINZA,
                              markersize=16,
                              label=f"Demais {len(restantes)} comunidades sem docente PPGCC ({resto} nós)"))
    ax.legend(handles=handles, loc="upper left", fontsize=13, frameon=True)
    ax.set_title(f"Rede completa: comunidades detectadas (Louvain, "
                 f"modularidade = {mod:.3f})", fontsize=24, fontweight="bold")
    ax.margins(0.08)
    plt.axis("off")
    plt.tight_layout()
    img = os.path.join(PASTA_SAIDA, "comunidades_rede_completa.png")
    plt.savefig(img, format="png", bbox_inches="tight")
    plt.close()
    print(f"\nImagem: {img}")


if __name__ == "__main__":
    main()
