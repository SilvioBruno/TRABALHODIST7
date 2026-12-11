
# Trabalho 7 — Implementação de Algoritmos de Busca em Sistemas P2P

## 1. Sobre o projeto

Este projeto foi desenvolvido para a disciplina de Computação Distribuída e tem como objetivo implementar e comparar algoritmos de busca em uma rede P2P (Peer-to-Peer) não estruturada.

O sistema permite construir uma rede a partir de um arquivo de configuração, validar sua estrutura e executar diferentes algoritmos para localizar recursos distribuídos entre os nós.

## 2. Algoritmos implementados

Foram implementados quatro algoritmos de busca:

### Flooding

O nó de origem envia requisições aos seus vizinhos, que propagam a busca para outros nós. A busca utiliza controle de nós visitados e limite de TTL para evitar propagação indefinida.

### Random Walk

O nó de origem inicia uma busca percorrendo aleatoriamente os vizinhos da rede. A execução é limitada pelo TTL e pode não encontrar o recurso.

### Informed Flooding

Utiliza o mecanismo de Flooding combinado com cache. Quando um nó possui informação sobre a localização de um recurso, essa informação pode evitar uma nova busca completa.

### Informed Random Walk

Combina a busca aleatória com informações armazenadas em cache. Os nós consultam suas informações locais antes de continuar a caminhada aleatória.

## 3. Estrutura do projeto

```text
TRABALHO7/
│
├── config/
│   ├── rede.json
│   ├── rede8.json
│   ├── rede12.json
│   └── rede20.json
│
├── src/
│   ├── __init__.py
│   ├── network.py
│   ├── validator.py
│   ├── search.py
│   ├── metrics.py
│   └── experiments.py
│
├── results/
│   ├── comparacao.csv
│   ├── comparacao_8_nos.csv
│   ├── comparacao_12_nos.csv
│   ├── comparacao_20_nos.csv
│   ├── cache_aquecido.csv
│   └── topologias.csv
│
├── hud/
│   └── index.html
├── hud.py
├── main.py
└── README.md
```

## 4. Funcionalidades

- Leitura de configurações de rede em JSON.
- Construção de uma rede P2P não estruturada.
- Validação da conectividade da rede.
- Verificação da quantidade mínima e máxima de vizinhos.
- Verificação de recursos e conexões entre os nós.
- Execução dos quatro algoritmos de busca.
- Controle de TTL.
- Armazenamento e consulta de informações em cache.
- Contabilização de mensagens e nós envolvidos.
- Execução de experimentos com diferentes topologias.
- Exportação dos resultados em arquivos CSV.
- HUD configurável para acompanhar a exploração dos nós.

## 5. Tecnologias utilizadas

- Python 3
- Estruturas de dados e algoritmos.
- Biblioteca `collections`.
- Biblioteca `random`.
- Biblioteca `json`.
- Biblioteca `csv`.
- Biblioteca `http.server`, usada pelo HUD.

## 6. Como executar

### Pré-requisitos

Ter Python 3 instalado.

### Execução

Na pasta principal do projeto, execute:

```bash
python main.py
```

O programa realiza a validação da rede e executa os experimentos configurados.

### HUD de exploração

Para ver a busca nó a nó, execute:

```bash
python hud.py
```

O navegador abre um painel em `http://127.0.0.1:8765`. Dá para escolher a rede, o algoritmo, o nó de origem, o recurso, o TTL, a semente do percurso aleatório e a velocidade da animação. A opção de cache aquecido repete a busca informada e mostra a consulta ao cache.

A animação usa os mesmos algoritmos de `src/search.py`. Cada passo registra o nó explorado, as mensagens enviadas, o retorno da resposta e, nos algoritmos informados, o uso do cache.

## 7. Configuração da rede

A rede é definida por um arquivo JSON localizado na pasta `config`.

A configuração contém:

- Quantidade de nós.
- Número mínimo de vizinhos.
- Número máximo de vizinhos.
- Recursos disponíveis em cada nó.
- Conexões entre os nós.

Exemplo simplificado:

```json
{
    "num_nodes": 3,
    "min_neighbors": 1,
    "max_neighbors": 2,
    "resources": {
        "n1": ["r1"],
        "n2": ["r2"],
        "n3": ["r3"]
    },
    "edges": [
        ["n1", "n2"],
        ["n2", "n3"],
        ["n1", "n3"]
    ]
}
```

## 8. Metodologia dos experimentos

Foram realizados experimentos para comparar o comportamento dos algoritmos considerando:

- Quantidade total de mensagens.
- Quantidade de nós envolvidos.
- Taxa de sucesso das buscas.
- Utilização de cache.
- Diferentes tamanhos de topologia.

Os experimentos de cache frio utilizaram 30 repetições por algoritmo.

Os experimentos de cache aquecido utilizaram cinco buscas consecutivas para cada algoritmo informado.

Também foram avaliadas topologias com 8, 12 e 20 nós, utilizando 30 repetições por algoritmo em cada configuração.

## 9. Resultados obtidos

### Taxa de sucesso nas diferentes topologias

| Topologia | Flooding | Random Walk |
|---|---:|---:|
| 8 nós | 100% | 80% |
| 12 nós | 100% | 73,33% |
| 20 nós | 100% | 63,33% |

Os algoritmos informados apresentaram os mesmos resultados dos respectivos algoritmos tradicionais nos experimentos com cache frio.

### Experimentos com cache aquecido

Nos experimentos realizados, após a primeira busca bem-sucedida, os algoritmos informados passaram a utilizar o cache.

As buscas seguintes apresentaram apenas duas mensagens e dois nós envolvidos, demonstrando a redução da comunicação quando a localização do recurso já está armazenada.

### Arquivos de resultados

Os resultados detalhados são exportados para a pasta `results`, em arquivos CSV.

## 10. Conclusão

A implementação permitiu comparar quatro estratégias de busca em redes P2P não estruturadas.

Os experimentos demonstraram que o Flooding apresentou maior taxa de sucesso nas topologias avaliadas, enquanto o Random Walk apresentou resultados variáveis em função do percurso aleatório.

O uso de cache nos algoritmos informados reduziu a quantidade de mensagens nas buscas subsequentes, mostrando o benefício do armazenamento de informações sobre a localização dos recursos.

## 11. Disciplina

**Disciplina:** Computação Distribuída

**Trabalho:** Trabalho 7 — Implementação de Algoritmos de Busca em Sistemas P2P
