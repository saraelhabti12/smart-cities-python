import random

class SimulationEvent:
    """Base class for simulation events."""
    def __init__(self, duration: int, u: str, v: str):
        self.duration = duration
        self.time_active = 0
        self.u = u
        self.v = v
        self.active = True
        self.e_type = "Generic"

    def apply(self, graph):
        pass

    def revert(self, graph):
        pass

    def update(self, graph):
        if not self.active:
            return
            
        self.time_active += 1
        if self.time_active >= self.duration:
            self.revert(graph)
            self.active = False

class AccidentEvent(SimulationEvent):
    def __init__(self, duration, u, v):
        super().__init__(duration, u, v)
        self.e_type = "Accident"
        
    def apply(self, graph):
        graph.block_road(self.u, self.v)
        
    def revert(self, graph):
        graph.unblock_road(self.u, self.v)

class TrafficJamEvent(SimulationEvent):
    def __init__(self, duration, u, v, severity: float = 0.8):
        super().__init__(duration, u, v)
        self.e_type = "Traffic Jam"
        self.severity = severity
        
    def apply(self, graph):
        graph.update_traffic(self.u, self.v, self.severity)
        
    def revert(self, graph):
        # Reset traffic. True density should be calculated by vehicles, 
        # but for simplicity we reset to 0 or a low base value.
        graph.update_traffic(self.u, self.v, 0.0)

class EventManager:
    def __init__(self):
        self.active_events = []
        
    def add_event(self, event: SimulationEvent, graph):
        event.apply(graph)
        self.active_events.append(event)
        
    def update(self, graph):
        for event in self.active_events:
            event.update(graph)
            
        # Clean up finished events
        self.active_events = [e for e in self.active_events if e.active]
        
    def clear(self, graph):
        for event in self.active_events:
            event.revert(graph)
        self.active_events.clear()
        
    def spawn_random_event(self, graph):
        """Randomly create an event on a random road."""
        edges = list(graph.G.edges())
        if not edges:
            return None
            
        u, v = random.choice(edges)
        
        # Check if already has event
        for e in self.active_events:
            if e.u == u and e.v == v:
                return None

        event_type = random.choices(
            ['accident', 'jam', 'none'], 
            weights=[0.1, 0.3, 0.6], 
            k=1
        )[0]
        
        duration = random.randint(300, 1000)
        
        if event_type == 'accident':
            event = AccidentEvent(duration, u, v)
            self.add_event(event, graph)
            return event
        elif event_type == 'jam':
            event = TrafficJamEvent(duration, u, v, severity=random.uniform(0.5, 1.0))
            self.add_event(event, graph)
            return event
            
        return None
