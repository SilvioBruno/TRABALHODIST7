from collections import deque
import random


def _emit(trace, request_messages, response_messages, kind, **fields):
    event = {
        "kind": kind,
        "request_messages": request_messages,
        "response_messages": response_messages,
    }
    event.update(fields)
    trace.append(event)


def _end_text(resource_id, found_node, total_messages, nodes_involved):
    if found_node is not None:
        return (
            f"Exploração encerrada: {resource_id} encontrado em {found_node}. "
            f"{total_messages} mensagens e {nodes_involved} nós envolvidos."
        )

    return (
        f"Exploração encerrada: {resource_id} não foi encontrado. "
        f"{total_messages} mensagens e {nodes_involved} nós envolvidos."
    )


def flooding(network, node_id, resource_id, ttl):

    if node_id not in network.nodes:
        raise ValueError("Nó inicial inexistente.")

    if ttl < 0:
        raise ValueError("O TTL não pode ser negativo.")

    queue = deque([(node_id, ttl)])
    visited = {node_id}
    parent = {node_id: None}

    request_messages = 0
    response_messages = 0
    found_node = None
    trace = []

    _emit(
        trace,
        request_messages,
        response_messages,
        "start",
        node=node_id,
        resource=resource_id,
        ttl=ttl,
        text=(
            f"Flooding parte de {node_id} em busca de {resource_id} "
            f"(TTL {ttl})."
        ),
    )

    while queue:

        current_node, remaining_ttl = queue.popleft()

        _emit(
            trace,
            request_messages,
            response_messages,
            "process",
            node=current_node,
            ttl=remaining_ttl,
            text=f"{current_node} é explorado (TTL {remaining_ttl}).",
        )

        if network.has_resource(current_node, resource_id):
            found_node = current_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "found",
                node=current_node,
                resource=resource_id,
                text=f"{current_node} possui o recurso {resource_id}.",
            )
            break

        if remaining_ttl == 0:
            _emit(
                trace,
                request_messages,
                response_messages,
                "ttl_expired",
                node=current_node,
                ttl=0,
                text=(
                    f"O TTL acabou em {current_node}; "
                    "a busca não segue por esse nó."
                ),
            )
            continue

        neighbors = sorted(network.get_neighbors(current_node))

        for neighbor in neighbors:

            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current_node

                request_messages += 1

                queue.append((neighbor, remaining_ttl - 1))

                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "message",
                    source=current_node,
                    target=neighbor,
                    ttl=remaining_ttl - 1,
                    text=(
                        f"{current_node} envia a busca para {neighbor} "
                        f"(TTL {remaining_ttl - 1})."
                    ),
                )

    if found_node is not None:

        current = found_node

        while parent[current] is not None:
            response_messages += 1
            previous = current
            current = parent[current]
            _emit(
                trace,
                request_messages,
                response_messages,
                "response",
                source=previous,
                target=current,
                text=f"A resposta volta de {previous} para {current}.",
            )

    total_messages = request_messages + response_messages

    _emit(
        trace,
        request_messages,
        response_messages,
        "end",
        found=found_node is not None,
        found_node=found_node,
        total_messages=total_messages,
        nodes_involved=len(visited),
        visited_nodes=sorted(visited),
        text=_end_text(
            resource_id,
            found_node,
            total_messages,
            len(visited),
        ),
    )

    return {
        "algorithm": "flooding",
        "found": found_node is not None,
        "resource": resource_id,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "trace": trace,
    }


def random_walk(network, node_id, resource_id, ttl, seed=None):

    if node_id not in network.nodes:
        raise ValueError("Nó inicial inexistente.")

    if ttl < 0:
        raise ValueError("O TTL não pode ser negativo.")

    rng = random.Random(seed)

    current_node = node_id
    visited = {node_id}
    path = [node_id]

    request_messages = 0
    response_messages = 0
    found_node = None
    trace = []

    _emit(
        trace,
        request_messages,
        response_messages,
        "start",
        node=node_id,
        resource=resource_id,
        ttl=ttl,
        text=(
            f"Random Walk parte de {node_id} em busca de {resource_id} "
            f"(TTL {ttl})."
        ),
    )

    while True:

        steps_taken = len(path) - 1
        remaining_ttl = ttl - steps_taken
        again = path.count(current_node) > 1
        verb = "é explorado novamente" if again else "é explorado"

        _emit(
            trace,
            request_messages,
            response_messages,
            "process",
            node=current_node,
            ttl=remaining_ttl,
            text=f"{current_node} {verb} (TTL {remaining_ttl}).",
        )

        if network.has_resource(current_node, resource_id):
            found_node = current_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "found",
                node=current_node,
                resource=resource_id,
                text=f"{current_node} possui o recurso {resource_id}.",
            )
            break

        if steps_taken >= ttl:
            _emit(
                trace,
                request_messages,
                response_messages,
                "ttl_expired",
                node=current_node,
                ttl=0,
                text=(
                    f"O TTL acabou em {current_node}; "
                    "a caminhada não continua."
                ),
            )
            break

        neighbors = sorted(network.get_neighbors(current_node))

        if not neighbors:
            _emit(
                trace,
                request_messages,
                response_messages,
                "blocked",
                node=current_node,
                text=f"{current_node} não tem vizinhos disponíveis.",
            )
            break

        next_node = rng.choice(neighbors)

        request_messages += 1
        previous = current_node
        current_node = next_node

        path.append(current_node)
        visited.add(current_node)

        _emit(
            trace,
            request_messages,
            response_messages,
            "message",
            source=previous,
            target=current_node,
            ttl=ttl - (len(path) - 1),
            text=f"{previous} segue para {current_node}.",
        )

    if found_node is not None:
        for step, index in enumerate(range(len(path) - 1, 0, -1), start=1):
            response_messages = step
            _emit(
                trace,
                request_messages,
                response_messages,
                "response",
                source=path[index],
                target=path[index - 1],
                text=f"A resposta volta de {path[index]} para {path[index - 1]}.",
            )

    total_messages = request_messages + response_messages

    _emit(
        trace,
        request_messages,
        response_messages,
        "end",
        found=found_node is not None,
        found_node=found_node,
        total_messages=total_messages,
        nodes_involved=len(visited),
        visited_nodes=sorted(visited),
        text=_end_text(
            resource_id,
            found_node,
            total_messages,
            len(visited),
        ),
    )

    return {
        "algorithm": "random_walk",
        "found": found_node is not None,
        "resource": resource_id,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "path": path,
        "trace": trace,
    }


def informed_flooding(network, node_id, resource_id, ttl):

    if node_id not in network.nodes:
        raise ValueError("Nó inicial inexistente.")

    if ttl < 0:
        raise ValueError("O TTL não pode ser negativo.")

    origin = node_id
    origin_cache = network.nodes[origin]["cache"]
    trace = []
    request_messages = 0
    response_messages = 0

    _emit(
        trace,
        request_messages,
        response_messages,
        "start",
        node=origin,
        resource=resource_id,
        ttl=ttl,
        text=(
            f"Informed Flooding parte de {origin} em busca de {resource_id} "
            f"(TTL {ttl})."
        ),
    )

    if resource_id in origin_cache:

        cached_node = origin_cache[resource_id]

        if cached_node not in network.nodes:
            del origin_cache[resource_id]
            _emit(
                trace,
                request_messages,
                response_messages,
                "cache_invalid",
                node=origin,
                resource=resource_id,
                text=(
                    f"O cache de {origin} para {resource_id} apontava para um "
                    "nó inexistente e foi descartado."
                ),
            )

        elif network.has_resource(cached_node, resource_id):

            request_count = 0 if cached_node == origin else 1
            response_count = 0 if cached_node == origin else 1

            _emit(
                trace,
                request_messages,
                response_messages,
                "cache_hit",
                node=origin,
                target=cached_node,
                resource=resource_id,
                text=(
                    f"{origin} consulta o cache e localiza {resource_id} "
                    f"em {cached_node}."
                ),
            )

            if cached_node != origin:
                request_messages = request_count
                response_messages = response_count
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "message",
                    source=origin,
                    target=cached_node,
                    text=f"{origin} consulta {cached_node}, indicado pelo cache.",
                )
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "found",
                    node=cached_node,
                    resource=resource_id,
                    text=f"{cached_node} possui o recurso {resource_id}.",
                )
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "response",
                    source=cached_node,
                    target=origin,
                    text=f"A resposta volta de {cached_node} para {origin}.",
                )
            else:
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "found",
                    node=cached_node,
                    resource=resource_id,
                    text=f"{cached_node} possui o recurso {resource_id}.",
                )

            total_messages = request_count + response_count
            involved = 1 if cached_node == origin else 2

            _emit(
                trace,
                request_messages,
                response_messages,
                "end",
                found=True,
                found_node=cached_node,
                total_messages=total_messages,
                nodes_involved=involved,
                visited_nodes=sorted({origin, cached_node}),
                cache_hit=True,
                text=_end_text(
                    resource_id,
                    cached_node,
                    total_messages,
                    involved,
                ),
            )

            return {
                "algorithm": "informed_flooding",
                "found": True,
                "resource": resource_id,
                "found_node": cached_node,
                "request_messages": request_count,
                "response_messages": response_count,
                "total_messages": total_messages,
                "nodes_involved": involved,
                "visited_nodes": sorted({origin, cached_node}),
                "cache_hit": True,
                "trace": trace,
            }

        else:
            del origin_cache[resource_id]
            _emit(
                trace,
                request_messages,
                response_messages,
                "cache_invalid",
                node=origin,
                resource=resource_id,
                text=(
                    f"O cache de {origin} para {resource_id} estava "
                    "desatualizado e foi descartado."
                ),
            )

    queue = deque([(origin, ttl)])
    visited = {origin}
    parent = {origin: None}

    found_node = None

    while queue:

        current_node, remaining_ttl = queue.popleft()

        _emit(
            trace,
            request_messages,
            response_messages,
            "process",
            node=current_node,
            ttl=remaining_ttl,
            text=f"{current_node} é explorado (TTL {remaining_ttl}).",
        )

        if network.has_resource(current_node, resource_id):
            found_node = current_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "found",
                node=current_node,
                resource=resource_id,
                text=f"{current_node} possui o recurso {resource_id}.",
            )
            break

        if remaining_ttl == 0:
            _emit(
                trace,
                request_messages,
                response_messages,
                "ttl_expired",
                node=current_node,
                ttl=0,
                text=(
                    f"O TTL acabou em {current_node}; "
                    "a busca não segue por esse nó."
                ),
            )
            continue

        neighbors = sorted(network.get_neighbors(current_node))

        for neighbor in neighbors:

            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current_node

                request_messages += 1

                queue.append((neighbor, remaining_ttl - 1))

                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "message",
                    source=current_node,
                    target=neighbor,
                    ttl=remaining_ttl - 1,
                    text=(
                        f"{current_node} envia a busca para {neighbor} "
                        f"(TTL {remaining_ttl - 1})."
                    ),
                )

    if found_node is not None:

        current = found_node

        while current is not None:

            network.nodes[current]["cache"][resource_id] = found_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "cache_store",
                node=current,
                target=found_node,
                resource=resource_id,
                text=(
                    f"{current} registra no cache que {resource_id} "
                    f"está em {found_node}."
                ),
            )

            if parent[current] is not None:
                response_messages += 1
                previous = current
                current = parent[current]
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "response",
                    source=previous,
                    target=current,
                    text=f"A resposta volta de {previous} para {current}.",
                )
            else:
                current = parent[current]

    total_messages = request_messages + response_messages

    _emit(
        trace,
        request_messages,
        response_messages,
        "end",
        found=found_node is not None,
        found_node=found_node,
        total_messages=total_messages,
        nodes_involved=len(visited),
        visited_nodes=sorted(visited),
        cache_hit=False,
        text=_end_text(
            resource_id,
            found_node,
            total_messages,
            len(visited),
        ),
    )

    return {
        "algorithm": "informed_flooding",
        "found": found_node is not None,
        "resource": resource_id,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "cache_hit": False,
        "trace": trace,
    }


def informed_random_walk(network, node_id, resource_id, ttl, seed=None):

    if node_id not in network.nodes:
        raise ValueError("Nó inicial inexistente.")

    if ttl < 0:
        raise ValueError("O TTL não pode ser negativo.")

    rng = random.Random(seed)

    current_node = node_id
    visited = {node_id}
    path = [node_id]

    request_messages = 0
    response_messages = 0
    found_node = None
    cache_hit = False
    trace = []

    _emit(
        trace,
        request_messages,
        response_messages,
        "start",
        node=node_id,
        resource=resource_id,
        ttl=ttl,
        text=(
            f"Informed Random Walk parte de {node_id} em busca de "
            f"{resource_id} (TTL {ttl})."
        ),
    )

    while True:

        steps_taken = len(path) - 1
        remaining_ttl = ttl - steps_taken
        again = path.count(current_node) > 1
        verb = "é explorado novamente" if again else "é explorado"

        _emit(
            trace,
            request_messages,
            response_messages,
            "process",
            node=current_node,
            ttl=remaining_ttl,
            text=f"{current_node} {verb} (TTL {remaining_ttl}).",
        )

        if network.has_resource(current_node, resource_id):
            found_node = current_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "found",
                node=current_node,
                resource=resource_id,
                text=f"{current_node} possui o recurso {resource_id}.",
            )
            break

        current_cache = network.nodes[current_node]["cache"]

        if resource_id in current_cache:

            cached_node = current_cache[resource_id]

            if (
                cached_node in network.nodes
                and network.has_resource(cached_node, resource_id)
            ):

                found_node = cached_node
                cache_hit = True

                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "cache_hit",
                    node=current_node,
                    target=cached_node,
                    resource=resource_id,
                    text=(
                        f"{current_node} consulta o cache e localiza "
                        f"{resource_id} em {cached_node}."
                    ),
                )

                if cached_node != current_node:
                    request_messages += 1
                    response_messages += 1
                    visited.add(cached_node)

                    _emit(
                        trace,
                        request_messages,
                        response_messages,
                        "message",
                        source=current_node,
                        target=cached_node,
                        text=(
                            f"{current_node} consulta {cached_node}, "
                            "indicado pelo cache."
                        ),
                    )
                    _emit(
                        trace,
                        request_messages,
                        response_messages,
                        "found",
                        node=cached_node,
                        resource=resource_id,
                        text=f"{cached_node} possui o recurso {resource_id}.",
                    )
                    _emit(
                        trace,
                        request_messages,
                        response_messages,
                        "response",
                        source=cached_node,
                        target=current_node,
                        text=(
                            f"A resposta volta de {cached_node} "
                            f"para {current_node}."
                        ),
                    )
                else:
                    _emit(
                        trace,
                        request_messages,
                        response_messages,
                        "found",
                        node=cached_node,
                        resource=resource_id,
                        text=f"{cached_node} possui o recurso {resource_id}.",
                    )

                break

            else:
                del current_cache[resource_id]
                _emit(
                    trace,
                    request_messages,
                    response_messages,
                    "cache_invalid",
                    node=current_node,
                    resource=resource_id,
                    text=(
                        f"O cache de {current_node} para {resource_id} "
                        "estava desatualizado e foi descartado."
                    ),
                )

        if len(path) - 1 >= ttl:
            _emit(
                trace,
                request_messages,
                response_messages,
                "ttl_expired",
                node=current_node,
                ttl=0,
                text=(
                    f"O TTL acabou em {current_node}; "
                    "a caminhada não continua."
                ),
            )
            break

        neighbors = sorted(network.get_neighbors(current_node))

        if not neighbors:
            _emit(
                trace,
                request_messages,
                response_messages,
                "blocked",
                node=current_node,
                text=f"{current_node} não tem vizinhos disponíveis.",
            )
            break

        next_node = rng.choice(neighbors)

        request_messages += 1
        previous = current_node
        current_node = next_node

        path.append(current_node)
        visited.add(current_node)

        _emit(
            trace,
            request_messages,
            response_messages,
            "message",
            source=previous,
            target=current_node,
            ttl=ttl - (len(path) - 1),
            text=f"{previous} segue para {current_node}.",
        )

    if found_node is not None:

        base_response = response_messages
        hops = len(path) - 1

        for step, index in enumerate(range(hops, 0, -1), start=1):
            response_messages = base_response + step
            _emit(
                trace,
                request_messages,
                response_messages,
                "response",
                source=path[index],
                target=path[index - 1],
                text=f"A resposta volta de {path[index]} para {path[index - 1]}.",
            )

        response_messages = base_response + hops

        for node in path:
            network.nodes[node]["cache"][resource_id] = found_node
            _emit(
                trace,
                request_messages,
                response_messages,
                "cache_store",
                node=node,
                target=found_node,
                resource=resource_id,
                text=(
                    f"{node} registra no cache que {resource_id} "
                    f"está em {found_node}."
                ),
            )

    total_messages = request_messages + response_messages

    _emit(
        trace,
        request_messages,
        response_messages,
        "end",
        found=found_node is not None,
        found_node=found_node,
        total_messages=total_messages,
        nodes_involved=len(visited),
        visited_nodes=sorted(visited),
        cache_hit=cache_hit,
        text=_end_text(
            resource_id,
            found_node,
            total_messages,
            len(visited),
        ),
    )

    return {
        "algorithm": "informed_random_walk",
        "found": found_node is not None,
        "resource": resource_id,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "path": path,
        "cache_hit": cache_hit,
        "trace": trace,
    }
