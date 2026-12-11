
def validate_network(network):
    errors = []

    if len(network.nodes) != network.num_nodes:
        errors.append("A quantidade de nós não corresponde ao num_nodes.")

    for node_id, data in network.nodes.items():

        degree = len(data["neighbors"])

        if degree < network.min_neighbors:
            errors.append(
                f"{node_id} possui menos vizinhos que o mínimo permitido."
            )

        if degree > network.max_neighbors:
            errors.append(
                f"{node_id} possui mais vizinhos que o máximo permitido."
            )

        if not data["resources"]:
            errors.append(f"{node_id} não possui recursos.")

        if node_id in data["neighbors"]:
            errors.append(f"{node_id} possui conexão consigo mesmo.")

    visited = set()
    start_node = next(iter(network.nodes), None)

    if start_node is not None:
        stack = [start_node]

        while stack:
            current = stack.pop()

            if current not in visited:
                visited.add(current)

                for neighbor in network.get_neighbors(current):
                    if neighbor not in visited:
                        stack.append(neighbor)

    if len(visited) != len(network.nodes):
        errors.append("A rede está particionada.")

    if errors:
        print("\n===== ERROS DE VALIDAÇÃO =====")

        for error in errors:
            print(f"- {error}")

        return False

    print("\n===== VALIDAÇÃO =====")
    print("Rede válida! Todas as verificações foram aprovadas.")

    return True
