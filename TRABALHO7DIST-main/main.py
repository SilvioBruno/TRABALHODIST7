
from src.network import P2PNetwork
from src.validator import validate_network
from src.experiments import (
    run_experiments,
    run_warm_cache_experiment,
    run_topology_experiments
)


network = P2PNetwork("config/rede.json")

if validate_network(network):

    print("\n===== EXPERIMENTO COM CACHE FRIO =====")

    results = run_experiments(
        network=network,
        repetitions=30,
        ttl=5
    )

    for result in results:
        print(f"\nAlgoritmo: {result['algorithm']}")
        print(f"Taxa de sucesso: {result['success_rate']:.2f}%")
        print(f"Média de mensagens: {result['average_messages']:.2f}")
        print(f"Média de nós: {result['average_nodes']:.2f}")

    print("\n===== EXPERIMENTO COM CACHE AQUECIDO =====")

    warm_results = run_warm_cache_experiment(
        network=network,
        repetitions=5,
        ttl=5
    )

    for result in warm_results:
        print(f"\nAlgoritmo: {result['algorithm']}")
        print(f"Busca: {result['attempt']}")
        print(f"Encontrado: {result['found']}")
        print(f"Cache utilizado: {result['cache_hit']}")
        print(f"Mensagens: {result['total_messages']}")
        print(f"Nós envolvidos: {result['nodes_involved']}")

    print("\n===== EXPERIMENTOS COM DIFERENTES TOPOLOGIAS =====")

    topology_results = run_topology_experiments()

    print("\n===== RESUMO DAS TOPOLOGIAS =====")

    for result in topology_results:
        print(f"\nTopologia: {result['topology']} nós")
        print(f"Algoritmo: {result['algorithm']}")
        print(f"Taxa de sucesso: {result['success_rate']:.2f}%")
        print(f"Média de mensagens: {result['average_messages']:.2f}")
        print(f"Média de nós: {result['average_nodes']:.2f}")

    print("\n===== ARQUIVOS GERADOS =====")
    print("results/comparacao.csv")
    print("results/cache_aquecido.csv")
    print("results/topologias.csv")

else:
    print("\nA rede inicial é inválida. Os experimentos não foram executados.")
