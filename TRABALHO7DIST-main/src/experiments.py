
import csv
import json
import os
from statistics import mean

from src.search import (
    flooding,
    random_walk,
    informed_flooding,
    informed_random_walk
)

from src.network import P2PNetwork
from src.validator import validate_network


def reset_caches(network):
    for node in network.nodes.values():
        node["cache"].clear()


def run_experiments(
    network,
    repetitions=30,
    ttl=5,
    node_id="n1",
    resource_id="r9",
    output_file="results/comparacao.csv"
):

    if repetitions <= 0:
        raise ValueError("O número de repetições deve ser positivo.")

    algorithms = {
        "flooding": flooding,
        "random_walk": random_walk,
        "informed_flooding": informed_flooding,
        "informed_random_walk": informed_random_walk
    }

    results = []

    for algorithm_name, algorithm_function in algorithms.items():

        messages = []
        nodes_involved = []
        successes = 0

        for seed in range(repetitions):

            reset_caches(network)

            parameters = {
                "network": network,
                "node_id": node_id,
                "resource_id": resource_id,
                "ttl": ttl
            }

            if algorithm_name in ["random_walk", "informed_random_walk"]:
                parameters["seed"] = seed

            result = algorithm_function(**parameters)

            messages.append(result["total_messages"])
            nodes_involved.append(result["nodes_involved"])

            if result["found"]:
                successes += 1

        summary = {
            "algorithm": algorithm_name,
            "repetitions": repetitions,
            "success_rate": (successes / repetitions) * 100,
            "average_messages": mean(messages),
            "average_nodes": mean(nodes_involved)
        }

        results.append(summary)

    output_directory = os.path.dirname(output_file)

    if output_directory:
        os.makedirs(output_directory, exist_ok=True)

    with open(output_file, "w", newline="", encoding="utf-8") as file:

        fieldnames = [
            "algorithm",
            "repetitions",
            "success_rate",
            "average_messages",
            "average_nodes"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    return results


def run_warm_cache_experiment(
    network,
    repetitions=5,
    ttl=5,
    node_id="n1",
    resource_id="r9"
):

    if repetitions <= 0:
        raise ValueError("O número de repetições deve ser positivo.")

    algorithms = {
        "informed_flooding": informed_flooding,
        "informed_random_walk": informed_random_walk
    }

    results = []

    for algorithm_name, algorithm_function in algorithms.items():

        reset_caches(network)

        for attempt in range(repetitions):

            parameters = {
                "network": network,
                "node_id": node_id,
                "resource_id": resource_id,
                "ttl": ttl
            }

            if algorithm_name == "informed_random_walk":
                parameters["seed"] = attempt

            result = algorithm_function(**parameters)

            results.append({
                "algorithm": algorithm_name,
                "attempt": attempt + 1,
                "found": result["found"],
                "cache_hit": result["cache_hit"],
                "total_messages": result["total_messages"],
                "nodes_involved": result["nodes_involved"]
            })

    os.makedirs("results", exist_ok=True)

    with open(
        "results/cache_aquecido.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "algorithm",
            "attempt",
            "found",
            "cache_hit",
            "total_messages",
            "nodes_involved"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    return results


def generate_topology(num_nodes, filename):

    if num_nodes < 5:
        raise ValueError("A topologia precisa ter pelo menos 5 nós.")

    resources = {}
    edges = set()

    for i in range(1, num_nodes + 1):
        resources[f"n{i}"] = [f"r{i}"]

    for i in range(1, num_nodes + 1):

        current = f"n{i}"
        next_node = f"n{(i % num_nodes) + 1}"
        second_node = f"n{((i + 1) % num_nodes) + 1}"

        edges.add(tuple(sorted((current, next_node))))
        edges.add(tuple(sorted((current, second_node))))

    config = {
        "num_nodes": num_nodes,
        "min_neighbors": 2,
        "max_neighbors": 4,
        "resources": resources,
        "edges": [list(edge) for edge in sorted(edges)]
    }

    output_directory = os.path.dirname(filename)

    if output_directory:
        os.makedirs(output_directory, exist_ok=True)

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(config, file, indent=4)

    return P2PNetwork(filename)


def run_topology_experiments():

    topology_sizes = [8, 12, 20]
    all_results = []

    for size in topology_sizes:

        print(f"\n===== TOPOLOGIA COM {size} NÓS =====")

        filename = f"config/rede{size}.json"

        network = generate_topology(size, filename)

        if not validate_network(network):
            print(f"Topologia com {size} nós inválida.")
            continue

        results = run_experiments(
            network=network,
            repetitions=30,
            ttl=10,
            node_id="n1",
            resource_id=f"r{size}",
            output_file=f"results/comparacao_{size}_nos.csv"
        )

        for result in results:

            result["topology"] = size
            all_results.append(result)

            print(
                f'{result["algorithm"]}: '
                f'{result["success_rate"]:.2f}% de sucesso | '
                f'{result["average_messages"]:.2f} mensagens | '
                f'{result["average_nodes"]:.2f} nós'
            )

    os.makedirs("results", exist_ok=True)

    with open(
        "results/topologias.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "topology",
            "algorithm",
            "repetitions",
            "success_rate",
            "average_messages",
            "average_nodes"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_results)

    return all_results
