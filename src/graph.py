import networkx as nx
import math

class CityGraph:
    """
    Represents the city road network using a directed graph.
    """
    def __init__(self):
        self.G = nx.DiGraph()

    def add_intersection(self, node_id: str, x: float, y: float, name: str = None):
        """Adds an intersection (node) to the graph."""
        self.G.add_node(node_id, pos=(x, y), name=name or node_id)

    def add_road(self, u: str, v: str, distance: float, speed_limit: float):
        """Adds a road (directed edge) between two intersections."""
        self.G.add_edge(
            u, v, 
            distance=distance, 
            speed_limit=speed_limit, 
            traffic_density=0.0, 
            blocked=False
        )

    def block_road(self, u: str, v: str):
        """Blocks a specific road."""
        if self.G.has_edge(u, v):
            self.G[u][v]['blocked'] = True

    def unblock_road(self, u: str, v: str):
        """Unblocks a specific road."""
        if self.G.has_edge(u, v):
            self.G[u][v]['blocked'] = False

    def update_traffic(self, u: str, v: str, density: float):
        """Updates traffic density on a specific road."""
        if self.G.has_edge(u, v):
            self.G[u][v]['traffic_density'] = density

    def get_weight(self, u: str, v: str, edge_attr: dict, ignore_traffic: bool = False) -> float:
        """
        Calculates the travel cost (weight) of a road.
        Cost is primarily based on travel time (distance / speed limit) 
        and is penalized by traffic density.
        """
        if edge_attr.get('blocked', False):
            return float('inf') # Infinite weight if blocked
            
        distance = edge_attr.get('distance', 1.0)
        speed_limit = edge_attr.get('speed_limit', 50.0)
        base_time = distance / speed_limit
        
        if ignore_traffic:
            return base_time
            
        traffic_density = edge_attr.get('traffic_density', 0.0)
        # Congestion factor increases time. Density 1.0 means double time.
        congestion_factor = 1.0 + traffic_density
        
        return base_time * congestion_factor

    def _heuristic(self, u: str, v: str) -> float:
        """Heuristic for A*: straight-line distance / max possible speed."""
        if u not in self.G.nodes or v not in self.G.nodes:
            return 0.0
            
        pos_u = self.G.nodes[u].get('pos', (0, 0))
        pos_v = self.G.nodes[v].get('pos', (0, 0))
        dist = math.dist(pos_u, pos_v)
        
        # Assume max speed is 80 as defined in config roughly, 
        # but using 100 to ensure admissibility
        max_speed = 100.0 
        return dist / max_speed

    def _weight_func(self, ignore_traffic: bool):
        def weight(u, v, d):
            return self.get_weight(u, v, d, ignore_traffic)
        return weight

    def shortest_path_dijkstra(self, source: str, target: str, ignore_traffic: bool = False):
        """Finds the shortest path using Dijkstra's algorithm."""
        try:
            path = nx.shortest_path(
                self.G, 
                source=source, 
                target=target, 
                weight=self._weight_func(ignore_traffic),
                method='dijkstra'
            )
            return path
        except nx.NetworkXNoPath:
            return None

    def shortest_path_astar(self, source: str, target: str, ignore_traffic: bool = False):
        """Finds the shortest path using A* algorithm."""
        try:
            path = nx.astar_path(
                self.G, 
                source=source, 
                target=target, 
                heuristic=self._heuristic,
                weight=self._weight_func(ignore_traffic)
            )
            return path
        except nx.NetworkXNoPath:
            return None
