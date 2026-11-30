import networkx as nx
import numpy as np
import matplotlib.pyplot as plt


def abreviar_nome(nome_completo):
    #Formata como 'PrimeiroNome\nIniciais' para caber perfeitamente no círculo
    partes = nome_completo.strip().split()
    if len(partes) <= 1:
        return nome_completo

    preposicoes = {"de", "da", "do", "dos", "das", "e"}
    primeiro_nome = partes[0]
    iniciais = []

    for parte in partes[1:]:
        if parte.lower() not in preposicoes:
            iniciais.append(parte[0].upper() + ".")

    if len(iniciais) > 0:
        return primeiro_nome + "\n" + " ".join(iniciais)
    return primeiro_nome


def separar_nos_sobrepostos(pos, distancia_minima=0.22, iteracoes=100):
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


#carrega o arquivo .graphml
caminho_arquivo = "resultados/rede_interna.graphml"
G = nx.read_graphml(caminho_arquivo)

#cria os rótulos em duas linhas
rotulos = {}
for no_id, atributos in G.nodes(data=True):
    nome_original = atributos.get("nome", no_id)
    rotulos[no_id] = abreviar_nome(nome_original)

#Layout inicial ignorando o peso das arestas (weight=None evita que parcerias fortes grudem)
pos = nx.spring_layout(G, k=1.1, weight=None, iterations=200, seed=42)

#Posiciona os nós isolados em um canto organizado para não achatar o grafo principal
isolados = list(nx.isolates(G))
for idx, no_iso in enumerate(isolados):
    pos[no_iso] = np.array([1.0, 0.5 - idx * 0.35])

#impedir qualquer sobreposição entre círculos
pos = separar_nos_sobrepostos(pos, distancia_minima=0.24)

#Desenha a figura
fig, ax = plt.subplots(figsize=(18, 14), dpi=300)

nx.draw_networkx_edges(
    G,
    pos,
    edge_color="black",
    width=1.4,
    alpha=0.75,
    ax=ax
)

nx.draw_networkx_nodes(
    G,
    pos,
    node_size=12000,
    node_color="#1565C0",
    edgecolors="black",
    linewidths=2.2,
    ax=ax
)

nx.draw_networkx_labels(
    G,
    pos,
    labels=rotulos,
    font_size=16.0,
    font_weight="bold",
    font_color="white",
    ax=ax
)

# Margem extra nas bordas para nenhum círculo ser cortado
ax.margins(0.12)
plt.axis("off")
plt.tight_layout()
plt.savefig("imagens/Grafos/grafo_pesquisadores_PPGCC.png", format="png", bbox_inches="tight")
plt.close()