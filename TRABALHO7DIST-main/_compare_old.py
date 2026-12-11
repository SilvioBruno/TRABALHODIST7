from collections import deque
import random

from src.network import P2PNetwork
from src.search import flooding, informed_flooding, informed_random_walk, random_walk


def flooding_old(network, node_id, resource_id, ttl):
    queue = deque([(node_id, ttl)])
    visited = {node_id}
    parent = {node_id: None}
    request_messages = 0
    response_messages = 0
    found_node = None
    while queue:
        current_node, remaining_ttl = queue.popleft()
        if network.has_resource(current_node, resource_id):
            found_node = current_node
            break
        if remaining_ttl == 0:
            continue
        neighbors = sorted(network.get_neighbors(current_node))
        for neighbor in neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current_node
                request_messages += 1
                queue.append((neighbor, remaining_ttl - 1))
    if found_node is not None:
        current = found_node
        while parent[current] is not None:
            response_messages += 1
            current = parent[current]
    total_messages = request_messages + response_messages
    return {
        "found": found_node is not None,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
    }


def random_walk_old(network, node_id, resource_id, ttl, seed=None):
    rng = random.Random(seed)
    current_node = node_id
    visited = {node_id}
    path = [node_id]
    request_messages = 0
    response_messages = 0
    found_node = None
    if network.has_resource(current_node, resource_id):
        found_node = current_node
    while found_node is None and len(path) - 1 < ttl:
        neighbors = sorted(network.get_neighbors(current_node))
        if not neighbors:
            break
        next_node = rng.choice(neighbors)
        request_messages += 1
        current_node = next_node
        path.append(current_node)
        visited.add(current_node)
        if network.has_resource(current_node, resource_id):
            found_node = current_node
    if found_node is not None:
        response_messages = len(path) - 1
    total_messages = request_messages + response_messages
    return {
        "found": found_node is not None,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "path": path,
    }


def informed_flooding_old(network, node_id, resource_id, ttl):
    origin = node_id
    origin_cache = network.nodes[origin]["cache"]
    if resource_id in origin_cache:
        cached_node = origin_cache[resource_id]
        if cached_node not in network.nodes:
            del origin_cache[resource_id]
        elif network.has_resource(cached_node, resource_id):
            request_count = 0 if cached_node == origin else 1
            response_count = 0 if cached_node == origin else 1
            return {
                "found": True,
                "found_node": cached_node,
                "request_messages": request_count,
                "response_messages": response_count,
                "total_messages": request_count + response_count,
                "nodes_involved": 1 if cached_node == origin else 2,
                "visited_nodes": sorted({origin, cached_node}),
                "cache_hit": True,
            }
        else:
            del origin_cache[resource_id]
    queue = deque([(origin, ttl)])
    visited = {origin}
    parent = {origin: None}
    request_messages = 0
    response_messages = 0
    found_node = None
    while queue:
        current_node, remaining_ttl = queue.popleft()
        if network.has_resource(current_node, resource_id):
            found_node = current_node
            break
        if remaining_ttl == 0:
            continue
        neighbors = sorted(network.get_neighbors(current_node))
        for neighbor in neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current_node
                request_messages += 1
                queue.append((neighbor, remaining_ttl - 1))
    if found_node is not None:
        current = found_node
        while current is not None:
            network.nodes[current]["cache"][resource_id] = found_node
            if parent[current] is not None:
                response_messages += 1
            current = parent[current]
    total_messages = request_messages + response_messages
    return {
        "found": found_node is not None,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "cache_hit": False,
    }


def informed_random_walk_old(network, node_id, resource_id, ttl, seed=None):
    rng = random.Random(seed)
    current_node = node_id
    visited = {node_id}
    path = [node_id]
    request_messages = 0
    response_messages = 0
    found_node = None
    cache_hit = False
    while True:
        if network.has_resource(current_node, resource_id):
            found_node = current_node
            break
        current_cache = network.nodes[current_node]["cache"]
        if resource_id in current_cache:
            cached_node = current_cache[resource_id]
            if cached_node in network.nodes and network.has_resource(cached_node, resource_id):
                found_node = cached_node
                cache_hit = True
                if cached_node != current_node:
                    request_messages += 1
                    response_messages += 1
                    visited.add(cached_node)
                break
            else:
                del current_cache[resource_id]
        if len(path) - 1 >= ttl:
            break
        neighbors = sorted(network.get_neighbors(current_node))
        if not neighbors:
            break
        next_node = rng.choice(neighbors)
        request_messages += 1
        current_node = next_node
        path.append(current_node)
        visited.add(current_node)
    if found_node is not None:
        response_messages += len(path) - 1
        for node in path:
            network.nodes[node]["cache"][resource_id] = found_node
    total_messages = request_messages + response_messages
    return {
        "found": found_node is not None,
        "found_node": found_node,
        "request_messages": request_messages,
        "response_messages": response_messages,
        "total_messages": total_messages,
        "nodes_involved": len(visited),
        "visited_nodes": sorted(visited),
        "path": path,
        "cache_hit": cache_hit,
    }


def caches(network):
    return {node: dict(data["cache"]) for node, data in sorted(network.nodes.items())}


def comparable(result):
    return {key: value for key, value in result.items() if key != "trace" and key != "algorithm" and key != "resource"}


def check(name, new, old, left_cache, right_cache):
    if comparable(new) != old or left_cache != right_cache:
        print("MISMATCH", name)
        print(" new", comparable(new))
        print(" old", old)
        print(" cache new", left_cache)
        print(" cache old", right_cache)
        return 1
    return 0


def main():
    failures = 0
    configs = ["config/rede.json", "config/rede8.json", "config/rede12.json", "config/rede20.json"]
    cases = []
    for config in configs:
        sample = P2PNetwork(config)
        resources = sorted({resource for data in sample.nodes.values() for resource in data["resources"]})
        nodes = list(sample.nodes)
        cases.append((config, nodes[0], resources[-1], 5, None))
        cases.append((config, nodes[0], resources[0], 0, 1))
        cases.append((config, nodes[0], "r999", 4, 2))
        for seed in range(12):
            cases.append((config, nodes[0], resources[-1], 6, seed))

    for config, node, resource, ttl, seed in cases:
        left = P2PNetwork(config)
        right = P2PNetwork(config)
        new = flooding(left, node, resource, ttl)
        old = flooding_old(right, node, resource, ttl)
        failures += check(f"flood {config} {node} {resource} {ttl}", new, old, caches(left), caches(right))

        left = P2PNetwork(config)
        right = P2PNetwork(config)
        new = random_walk(left, node, resource, ttl, seed)
        old = random_walk_old(right, node, resource, ttl, seed)
        failures += check(f"walk {config} {resource} ttl{ttl} seed{seed}", new, old, caches(left), caches(right))

        for warm in (False, True):
            left = P2PNetwork(config)
            right = P2PNetwork(config)
            if warm:
                informed_flooding(left, node, resource, ttl)
                informed_flooding_old(right, node, resource, ttl)
            new = informed_flooding(left, node, resource, ttl)
            old = informed_flooding_old(right, node, resource, ttl)
            failures += check(f"iflood warm={warm} {config} {resource}", new, old, caches(left), caches(right))

            left = P2PNetwork(config)
            right = P2PNetwork(config)
            if warm:
                informed_random_walk(left, node, resource, ttl, seed)
                informed_random_walk_old(right, node, resource, ttl, seed)
            new = informed_random_walk(left, node, resource, ttl, seed)
            old = informed_random_walk_old(right, node, resource, ttl, seed)
            failures += check(
                f"iwalk warm={warm} {config} {resource} seed{seed}",
                new,
                old,
                caches(left),
                caches(right),
            )

    print("failures", failures)


if __name__ == "__main__":
    main()
