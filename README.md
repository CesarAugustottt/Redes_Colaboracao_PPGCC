# Rede de Colaboração do PPGCC/UFOP

Mapeamento e análise topológica da rede de colaboração científica do Programa de Pós-Graduação em Ciência da Computação (PPGCC/UFOP) utilizando dados do OpenAlex e métricas de Redes Complexas (NetworkX).

## Como rodar

Execute todo o pipeline de coleta, geração de grafos e cálculo de métricas com:
```bash
make
```

Ou execute etapas específicas individualmente:
* `make coleta`: baixa os dados do OpenAlex e gera os arquivos `.graphml`.
* `make grafos`: gera as visualizações das redes interna e completa.
* `make metricas`: executa todos os scripts de análise topológica e salva tabelas/gráficos.
* `make limpar`: remove os arquivos gerados em `imagens/` e `resultados/`.

## Antes de rodar com dados reais
Preencha dados/linhas_pesquisa.csv (colunas linha e/ou laboratorio, uma linha por professor). Use os nomes de dados/linhaDePesquisa.txt na coluna linha. Sem isso, a comparação de comunidades × laboratórios e a análise de pontes interdisciplinares são puladas.

## Estrutura e Arquivos

| Arquivo | Tema | Função |
| --- | --- | --- |
| `00_coletarDados.py` | Coleta de Dados | Coleta obras e perfis via API do OpenAlex (cache_openalex/) e gera rede_completa.graphml e rede_interna.graphml. |
| `gerar_grafo_interno.py` | Visualização | Gera o grafo visual de colaboração apenas entre os docentes permanentes do PPGCC. |
| `gerar_grafo_completo.py` | Visualização | Gera o grafo global destacando os docentes do PPGCC e suas redes de coautores externos. |
| `01_hubs.py` | Centralidade de Grau | Identifica os principais hubs da rede (maior grau $k$ e maior força $s$ de coautoria). |
| `02_distribuicao_graus.py` | Lei de Potência / Scale-Free | Analisa a distribuição de graus $P(k)$, ajuste de lei de potência ($\gamma$) e comparação com modelos aleatórios (Erdős–Rényi) e Barabási–Albert. |
| `03_correlacao_graus.py` | Assortatividade | Calcula a assortatividade de grau ($r$) e a correlação de graus entre vizinhos ($k_{nn}$) para verificar se hubs se conectam entre si. |
| `04_betweenness.py` | Intermediação (Pontes) | Calcula a centralidade de intermediação (*Betweenness Centrality*) para identificar pesquisadores que conectam diferentes grupos/linhas. |
| `05_publicacoes.py` | Produtividade e Impacto | Gera rankings comparativos de total de publicações, força interna de coautoria e número de citações por docente. |
| `06_contatos_externos.py` | Alcance Institucional | Mapeia a proporção de colaborações internas (PPGCC), na UFOP, nacionais (Brasil) e internacionais. |
| `07_contatos_importantes.py` | Parceiros Estratégicos | Identifica os principais colaboradores externos (fora do PPGCC) em volume de coautorias e impacto. |
| `08_comunidades_interna.py` | Modularidade (Interna) | Detecta comunidades na rede interna pelo algoritmo Louvain e cruza com as linhas de pesquisa/laboratórios do programa. |
| `09_comunidades_completa.py` | Modularidade (Completa) | Detecta comunidades na rede completa (incluindo coautores externos) pelo algoritmo Louvain. |
| `10_robustez.py` | Percolação e Conectividade | Faz remoções sucessivas dos hubs e analisa. |
| `11_robustez_remocao.py` | Falhas vs. Ataques | Simula a fragmentação da rede sob remoção aleatória (falhas) versus remoção direcionada de hubs (ataques). |