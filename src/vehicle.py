import math

class Vehicle:
    """Base class for all vehicles."""
    def __init__(self, v_id: str, start_node: str, destination: str, path: list):
        self.id = v_id
        self.current_node = start_node
        self.destination = destination
        self.path = path.copy() if path else []
        
        self.status = "moving" # moving, stopped, arrived
        self.total_time = 0.0
        self.reroute_count = 0
        
        # Position variables
        self.next_node = None
        if len(self.path) > 1:
            self.next_node = self.path[1]
            self.path.pop(0) # Remove start_node
            
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.progress = 0.0 # Progress along current edge (0.0 to 1.0)
        
        # Overridden by subclasses
        self.v_type = "Generic"
        self.base_speed = 1.0 
        self.color = (255, 255, 255)
        self.ignore_traffic = False

    def init_position(self, graph):
        if self.current_node in graph.G.nodes:
            pos = graph.G.nodes[self.current_node]['pos']
            self.pos_x = pos[0]
            self.pos_y = pos[1]

    def move(self, graph, dt=1.0):
        if self.status != "moving":
            return

        self.total_time += dt

        if self.current_node == self.destination or not self.next_node:
            self.status = "arrived"
            return

        # Get edge data
        if not graph.G.has_edge(self.current_node, self.next_node):
            # Road was removed or invalid state
            self.stop()
            return
            
        edge_data = graph.G[self.current_node][self.next_node]
        
        # Check if blocked
        if edge_data.get('blocked', False):
            self.stop() # Wait for reroute
            return

        # Calculate actual speed
        speed_limit = edge_data.get('speed_limit', 50.0)
        traffic_density = edge_data.get('traffic_density', 0.0)
        
        # Speed modifier based on traffic
        speed_modifier = 1.0
        if not self.ignore_traffic:
            speed_modifier = max(0.2, 1.0 - traffic_density)
            
        actual_speed = self.base_speed * (speed_limit / 50.0) * speed_modifier
        
        distance = edge_data.get('distance', 100.0)
        
        # Update progress with delta time
        self.progress += (actual_speed * dt) / distance
        
        # Update physical position
        pos_start = graph.G.nodes[self.current_node]['pos']
        pos_end = graph.G.nodes[self.next_node]['pos']
        
        self.pos_x = pos_start[0] + (pos_end[0] - pos_start[0]) * self.progress
        self.pos_y = pos_start[1] + (pos_end[1] - pos_start[1]) * self.progress

        # Reached next node
        if self.progress >= 1.0:
            self.current_node = self.next_node
            self.progress = 0.0
            
            # Snap to node exact position
            self.pos_x = pos_end[0]
            self.pos_y = pos_end[1]
            
            if self.current_node == self.destination:
                self.status = "arrived"
                self.next_node = None
            elif self.path:
                self.next_node = self.path.pop(0)
            else:
                # Reached end of path but not destination? Should reroute.
                self.stop()

    def reroute(self, new_path: list):
        if not new_path:
            return
        self.path = new_path.copy()
        self.reroute_count += 1
        
        if self.current_node == self.path[0]:
            self.path.pop(0)
            
        if self.path:
            self.next_node = self.path.pop(0)
            self.progress = 0.0
            self.resume()
            
    def stop(self):
        self.status = "stopped"
        
    def resume(self):
        self.status = "moving"

class Car(Vehicle):
    def __init__(self, v_id, start_node, destination, path):
        super().__init__(v_id, start_node, destination, path)
        self.v_type = "Car"
        self.base_speed = 2.0
        self.color = (0, 0, 255)

class Bus(Vehicle):
    def __init__(self, v_id, start_node, destination, path):
        super().__init__(v_id, start_node, destination, path)
        self.v_type = "Bus"
        self.base_speed = 1.2
        self.color = (255, 255, 0)

class Truck(Vehicle):
    def __init__(self, v_id, start_node, destination, path):
        super().__init__(v_id, start_node, destination, path)
        self.v_type = "Truck"
        self.base_speed = 1.0
        self.color = (128, 0, 128)

class EmergencyVehicle(Vehicle):
    def __init__(self, v_id, start_node, destination, path):
        super().__init__(v_id, start_node, destination, path)
        self.v_type = "Emergency"
        self.base_speed = 3.0
        self.color = (255, 0, 0)
        self.ignore_traffic = True