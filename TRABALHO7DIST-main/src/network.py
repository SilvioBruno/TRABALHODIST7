
import json


class P2PNetwork:

    def __init__(self, config_path):
        self.nodes = {}
        self.load_network(config_path)

    def load_network(self, config_path):

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.num_nodes = config["num_nodes"]
        self.min_neighbors = config["min_neighbors"]
        self.max_neighbors = config["max_neighbors"]

        for node_id, resources in config["resources"].items():
            self.nodes[node_id] = {
                "resources": set(resources),
                "neighbors": set(),
                "cache": {}
            }

        for node_a, node_b in config["edges"]:
            self.nodes[node_a]["neighbors"].add(node_b)
            self.nodes[node_b]["neighbors"].add(node_a)

    def get_neighbors(self, node_id):
        return self.nodes[node_id]["neighbors"]

    def has_resource(self, node_id, resource_id):
        return resource_id in self.nodes[node_id]["resources"]

    def show_network(self):

        print("\n===== REDE P2P =====")

        for node_id, data in self.nodes.items():
            print(f"\nNó: {node_id}")
            print(f"Recursos: {sorted(data['resources'])}")
            print(f"Vizinhos: {sorted(data['neighbors'])}")
            print(f"Cache: {data['cache']}")
