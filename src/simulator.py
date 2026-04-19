import json
import random
import uuid
from src.graph import CityGraph
from src.vehicle import Car, Bus, Truck, EmergencyVehicle
from src.events import EventManager, AccidentEvent, TrafficJamEvent

class Simulator:
    def __init__(self, config_path: str):
        self.graph = CityGraph()
        self.event_manager = EventManager()
        self.vehicles = []
        
        # State & Config
        self.config_path = config_path
        self.spawn_rate = 0.05
        self.ticks = 0.0
        self.presentation_mode = False
        
        # Modes: "Normal", "Dynamic", "Emergency"
        self.mode = "Dynamic" 
        self.algorithm = "dijkstra" # "dijkstra" or "astar"
        
        # Stats
        self.stats = {
            "total_spawned": 0,
            "arrived": 0,
            "reroutes": 0,
            "avg_travel_time": 0.0,
            "blocked_roads": 0,
            "history": [] # To store (ticks, active_vehicles, congestion, reroutes) for charting
        }
        self._total_travel_time_arrived = 0.0
        
        self.load_config()

    def load_config(self):
        with open(self.config_path, 'r') as f:
            data = json.load(f)
            
        for node_id, pos in data['nodes'].items():
            self.graph.add_intersection(node_id, pos['x'], pos['y'], name=pos.get('name'))
            
        for road in data['roads']:
            self.graph.add_road(
                road['source'], 
                road['target'], 
                road['distance'], 
                road['speed_limit']
            )
            
        initial_v = data.get('initial_vehicles', 10)
        self.spawn_rate = data.get('spawn_rate', 0.05)
        
        for _ in range(initial_v):
            self.spawn_vehicle()

    def find_path(self, source, target, ignore_traffic=False):
        if self.algorithm == "dijkstra":
            return self.graph.shortest_path_dijkstra(source, target, ignore_traffic)
        else:
            return self.graph.shortest_path_astar(source, target, ignore_traffic)

    def spawn_vehicle(self, v_type=None, source=None, target=None):
        nodes = list(self.graph.G.nodes)
        if len(nodes) < 2:
            return
            
        if not source:
            source = random.choice(nodes)
        if not target:
            target = random.choice([n for n in nodes if n != source])
            
        v_id = str(uuid.uuid4())[:8]
        
        if not v_type:
            v_type = random.choices(
                ['car', 'bus', 'truck', 'emergency'],
                weights=[0.6, 0.2, 0.15, 0.05],
                k=1
            )[0]
            
        # Emergency vehicles ignore traffic in routing if mode is emergency
        ignore_traffic = (v_type == 'emergency' or self.mode == "Normal")
        
        path = self.find_path(source, target, ignore_traffic)
        
        if not path:
            return # No path available
            
        if v_type == 'car':
            v = Car(v_id, source, target, path)
        elif v_type == 'bus':
            v = Bus(v_id, source, target, path)
        elif v_type == 'truck':
            v = Truck(v_id, source, target, path)
        else:
            v = EmergencyVehicle(v_id, source, target, path)
            
        v.init_position(self.graph)
        self.vehicles.append(v)
        self.stats["total_spawned"] += 1
        
    def trigger_manual_event(self, e_type):
        edges = list(self.graph.G.edges())
        if not edges: return
        u, v = random.choice(edges)
        
        duration = random.randint(500, 1500)
        if e_type == "accident":
            event = AccidentEvent(duration, u, v)
        else:
            event = TrafficJamEvent(duration, u, v, severity=0.9)
            
        self.event_manager.add_event(event, self.graph)

    def trigger_emergency_event(self):
        self.spawn_vehicle(v_type="emergency")

    def update_road_traffic(self):
        # Reset dynamic traffic density from vehicles
        for u, v, data in self.graph.G.edges(data=True):
            if not any(e.u == u and e.v == v for e in self.event_manager.active_events if e.e_type == "Traffic Jam"):
                data['traffic_density'] = 0.0
                
        # Count vehicles on roads
        for v in self.vehicles:
            if v.status == "moving" and v.next_node:
                if self.graph.G.has_edge(v.current_node, v.next_node):
                    # Add small density per vehicle
                    self.graph.G[v.current_node][v.next_node]['traffic_density'] += 0.05
                    # Cap at 1.0 (100% density)
                    self.graph.G[v.current_node][v.next_node]['traffic_density'] = min(
                        1.0, self.graph.G[v.current_node][v.next_node]['traffic_density']
                    )

    def tick(self, dt=1.0):
        # We track continuous time with dt
        old_ticks = int(self.ticks)
        self.ticks += dt
        new_ticks = int(self.ticks)
        
        tick_crossed = new_ticks > old_ticks
        
        # Presentation mode auto-events - trigger when an integer tick boundary is crossed
        if self.presentation_mode and tick_crossed:
            if new_ticks % 200 == 0:
                self.trigger_manual_event(random.choice(["accident", "jam"]))
            if new_ticks % 500 == 0:
                self.trigger_emergency_event()

        # Random spawning (scaled by dt)
        if random.random() < self.spawn_rate * dt:
            self.spawn_vehicle()
            
        # Random events (scaled by dt)
        if random.random() < 0.005 * dt:
            self.event_manager.spawn_random_event(self.graph)
            
        # Update event manager only once per integer tick roughly, or scale event duration 
        # But we can just call it once per frame and let it handle time if we refactored it
        # Events currently use `time_active += 1`. We need them to use dt ideally, but 
        # calling it once per tick crossed works perfectly.
        if tick_crossed:
            self.event_manager.update(self.graph)
            
        # Road traffic should be continuously updated based on vehicle positions
        self.update_road_traffic()
        
        # Update vehicles
        for v in self.vehicles:
            v.move(self.graph, dt)
            
            # Dynamic Rerouting Logic (only check periodically or when crossing node, 
            # to save CPU. But for now keep it as is, just add a small random check delay
            # to improve performance).
            if v.status == "moving" and self.mode in ["Dynamic", "Emergency"]:
                if random.random() < 0.1 * dt: # limit check frequency
                    # Check if path is blocked or highly congested ahead
                    needs_reroute = False
                    
                    # Check next immediate edge
                    if v.next_node and self.graph.G.has_edge(v.current_node, v.next_node):
                        edge_data = self.graph.G[v.current_node][v.next_node]
                        if edge_data.get('blocked', False):
                            needs_reroute = True
                        elif edge_data.get('traffic_density', 0.0) > 0.8 and not v.ignore_traffic:
                            if random.random() < 0.2: 
                                needs_reroute = True
                    
                    if needs_reroute:
                        ignore_traffic = (v.ignore_traffic or self.mode == "Normal")
                        new_path = self.find_path(v.current_node, v.destination, ignore_traffic)
                        if new_path:
                            v.reroute(new_path)
                            self.stats["reroutes"] += 1
                        else:
                            v.stop()
                
            elif v.status == "stopped" and self.mode in ["Dynamic", "Emergency"]:
                 # If stopped due to blockage, try rerouting
                 ignore_traffic = (v.ignore_traffic or self.mode == "Normal")
                 new_path = self.find_path(v.current_node, v.destination, ignore_traffic)
                 if new_path:
                     v.reroute(new_path)
                     self.stats["reroutes"] += 1
        
        # Clean up arrived vehicles
        arrived = [v for v in self.vehicles if v.status == "arrived"]
        for v in arrived:
            self.stats["arrived"] += 1
            self._total_travel_time_arrived += v.total_time
            self.vehicles.remove(v)
            
        if self.stats["arrived"] > 0:
            self.stats["avg_travel_time"] = self._total_travel_time_arrived / self.stats["arrived"]
            
        # Update blocked roads stat
        self.stats["blocked_roads"] = sum(1 for u, v, d in self.graph.G.edges(data=True) if d.get('blocked', False))

        # Record history
        if tick_crossed and new_ticks % 10 == 0:
            avg_congestion = 0
            edges = list(self.graph.G.edges(data=True))
            if edges:
                avg_congestion = sum(d.get('traffic_density', 0.0) for _, _, d in edges) / len(edges)
            self.stats["history"].append((new_ticks, len(self.vehicles), avg_congestion, self.stats["reroutes"]))
            if len(self.stats["history"]) > 100:
                self.stats["history"].pop(0)