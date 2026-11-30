PYTHON = python3

.PHONY: all coleta grafos metricas limpar

# Roda tudo em ordem (executar apenas 'make' chama este alvo)
all: coleta grafos metricas

# 1. Coleta de dados
coleta:
	$(PYTHON) 00_coletarDados.py

# 2. Geração dos grafos
grafos:
	$(PYTHON) gerar_grafo_interno.py
	$(PYTHON) gerar_grafo_completo.py

# 3. Métricas e gráficos de barras (adicione os outros scripts aqui)
metricas:
	$(PYTHON) 01_hubs.py
	$(PYTHON) 02_distribuicao_graus.py
	$(PYTHON) 03_correlacao_graus.py
	$(PYTHON) 04_betweenness.py
	$(PYTHON) 05_publicacoes.py
	$(PYTHON) 06_contatos_externos.py
	$(PYTHON) 07_contatos_importantes.py
	$(PYTHON) 08_comunidades_interna.py
	$(PYTHON) 09_comunidades_completa.py
	$(PYTHON) 10_robustez.py
	$(PYTHON) 11_robustez_remocao.py

# Remove imagens e resultados gerados para recomeçar do zero
limpar:
	rm -rf imagens/* resultados/*