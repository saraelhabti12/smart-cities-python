import pygame
import sys
import math

class Button:
    def __init__(self, x, y, width, height, text, font, bg_color, text_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.base_color = bg_color
        self.bg_color = bg_color
        self.text_color = text_color
        self.hovered = False
        self.hover_progress = 0.0
        
    def draw(self, surface, text_cache_func):
        # Smooth hover effect
        if self.hovered:
            self.hover_progress = min(1.0, self.hover_progress + 0.1)
        else:
            self.hover_progress = max(0.0, self.hover_progress - 0.1)
            
        # Lighten color based on hover
        color = tuple(min(255, int(c + 40 * self.hover_progress)) for c in self.base_color)
        
        # Shadow
        shadow_rect = self.rect.copy()
        shadow_rect.y += 4
        pygame.draw.rect(surface, (15, 15, 20), shadow_rect, border_radius=8)
        
        # Button body
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        
        # Text
        text_surf = text_cache_func(self.text, self.font, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
        
    def check_hover(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)
        
    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.hovered:
                return True
        return False

class Visualizer:
    def __init__(self, simulator):
        pygame.init()
        pygame.mixer.init()
        self.sim = simulator
        self.width = 1280
        self.height = 720
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Smart City Traffic AI Simulator")
        
        self.clock = pygame.time.Clock()
        self.fps = 60
        self.paused = False
        
        self.selected_node = None
        
        # Fonts
        self.font_title = pygame.font.SysFont("Segoe UI", 28, bold=True)
        self.font_subtitle = pygame.font.SysFont("Segoe UI", 14, italic=True)
        self.font_large = pygame.font.SysFont("Segoe UI", 22, bold=True)
        self.font_medium = pygame.font.SysFont("Segoe UI", 16, bold=True)
        self.font_small = pygame.font.SysFont("Segoe UI", 12, bold=True)
        
        # Colors
        self.c_bg = (18, 20, 28)
        self.c_panel = (28, 32, 45)
        self.c_panel_border = (45, 52, 70)
        self.c_text = (220, 230, 245)
        self.c_text_muted = (150, 160, 180)
        
        self.c_road_free = (46, 204, 113)
        self.c_road_medium = (241, 196, 15)
        self.c_road_busy = (230, 126, 34)
        self.c_road_jammed = (231, 76, 60)
        self.c_road_blocked = (139, 0, 0)
        
        self.c_node = (80, 100, 140)
        self.c_node_hub = (100, 200, 255)
        
        # Optimization: Caches
        self.text_cache = {}
        self.glow_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._init_vehicle_surfaces()
        
        self.buttons = []
        self._init_ui()

    def get_text_surface(self, text, font, color, use_cache=True):
        if not use_cache:
            return font.render(text, True, color)
            
        key = (text, font, color)
        if key not in self.text_cache:
            self.text_cache[key] = font.render(text, True, color)
        return self.text_cache[key]

    def _init_vehicle_surfaces(self):
        self.v_surfs = {}
        self.v_shadows = {}
        
        def create_shadow(surf):
            shadow = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            shadow.fill((0,0,0,0))
            mask = pygame.mask.from_surface(surf)
            shadow_black = mask.to_surface(setcolor=(0,0,0,100), unsetcolor=(0,0,0,0))
            return shadow_black

        # Car
        surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.rect(surf, (52, 152, 219), pygame.Rect(5, 10, 20, 10), border_radius=3)
        self.v_surfs["Car"] = surf
        
        # Bus
        surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.rect(surf, (241, 196, 15), pygame.Rect(2, 8, 26, 14), border_radius=2)
        self.v_surfs["Bus"] = surf
        
        # Truck
        surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.rect(surf, (155, 89, 182), pygame.Rect(0, 6, 30, 16), border_radius=2)
        self.v_surfs["Truck"] = surf
        
        # Emergency (Off)
        surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.rect(surf, (231, 76, 60), pygame.Rect(4, 8, 22, 12), border_radius=3)
        pygame.draw.circle(surf, (255, 0, 0), (15, 14), 4)
        self.v_surfs["Emergency_off"] = surf
        
        # Emergency (On)
        surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.rect(surf, (255, 255, 255), pygame.Rect(4, 8, 22, 12), border_radius=3)
        pygame.draw.circle(surf, (0, 0, 255), (15, 14), 4)
        self.v_surfs["Emergency_on"] = surf

        for k, v in self.v_surfs.items():
            self.v_shadows[k] = create_shadow(v)

    def _init_ui(self):
        btn_x = 20
        btn_w = 180
        btn_h = 36
        spacing = 46
        start_y = 100
        
        self.btn_pause = Button(btn_x, start_y, btn_w, btn_h, "Pause / Resume", self.font_medium, (60, 80, 120), (255, 255, 255))
        self.btn_add_veh = Button(btn_x, start_y + spacing*1, btn_w, btn_h, "Add Vehicle", self.font_medium, (46, 204, 113), (20, 20, 20))
        self.btn_accident = Button(btn_x, start_y + spacing*2, btn_w, btn_h, "Trigger Accident", self.font_medium, (231, 76, 60), (255, 255, 255))
        self.btn_traffic = Button(btn_x, start_y + spacing*3, btn_w, btn_h, "Trigger Traffic Jam", self.font_medium, (241, 196, 15), (20, 20, 20))
        self.btn_emergency = Button(btn_x, start_y + spacing*4, btn_w, btn_h, "Spawn Emergency", self.font_medium, (200, 50, 80), (255, 255, 255))
        self.btn_algo = Button(btn_x, start_y + spacing*5, btn_w, btn_h, "Toggle Algo", self.font_medium, (155, 89, 182), (255, 255, 255))
        self.btn_mode = Button(btn_x, start_y + spacing*6, btn_w, btn_h, "Toggle Mode", self.font_medium, (52, 152, 219), (255, 255, 255))
        
        self.buttons = [
            self.btn_pause, self.btn_add_veh, self.btn_accident, 
            self.btn_traffic, self.btn_emergency, self.btn_algo, self.btn_mode
        ]

    def _get_road_color(self, traffic, blocked):
        if blocked:
            return self.c_road_blocked
        if traffic > 0.8:
            return self.c_road_jammed
        elif traffic > 0.5:
            return self.c_road_busy
        elif traffic > 0.2:
            return self.c_road_medium
        return self.c_road_free

    def draw_graph(self):
        # Clear global glow surface
        self.glow_surface.fill((0, 0, 0, 0))
        
        for u, v, data in self.sim.graph.G.edges(data=True):
            pos_u = self.sim.graph.G.nodes[u]['pos']
            pos_v = self.sim.graph.G.nodes[v]['pos']
            
            traffic = data.get('traffic_density', 0.0)
            blocked = data.get('blocked', False)
            base_color = self._get_road_color(traffic, blocked)
            
            offset = 5
            dx = pos_v[0] - pos_u[0]
            dy = pos_v[1] - pos_u[1]
            length = math.hypot(dx, dy)
            if length == 0: continue
            nx = -dy / length * offset
            ny = dx / length * offset
            
            start_pos = (pos_u[0] + nx, pos_u[1] + ny)
            end_pos = (pos_v[0] + nx, pos_v[1] + ny)

            # Draw Glow to single surface
            pygame.draw.line(self.glow_surface, (*base_color, 30), start_pos, end_pos, 12)
            pygame.draw.line(self.glow_surface, (*base_color, 80), start_pos, end_pos, 8)
            
            # Main road line
            pygame.draw.line(self.screen, base_color, start_pos, end_pos, 3)
            
            # Direction indicator (tiny arrow)
            mx = start_pos[0] + dx * 0.7
            my = start_pos[1] + dy * 0.7
            pygame.draw.circle(self.screen, base_color, (int(mx), int(my)), 2)

        # Blit global glow surface ONCE
        self.screen.blit(self.glow_surface, (0, 0))

        # Draw intersections and labels
        mouse_pos = pygame.mouse.get_pos()
        for node, data in self.sim.graph.G.nodes(data=True):
            pos = data['pos']
            name = data.get('name', node)
            is_hub = len(name) > 1
            
            node_color = self.c_node_hub if is_hub else self.c_node
            radius = 10 if is_hub else 6
            
            pygame.draw.circle(self.screen, node_color, (int(pos[0]), int(pos[1])), radius)
            pygame.draw.circle(self.screen, (255, 255, 255), (int(pos[0]), int(pos[1])), radius, 1)
            
            # Text using cache
            text = self.get_text_surface(name, self.font_small, (255, 255, 255))
            text_rect = text.get_rect(center=(pos[0], pos[1] - 18))
            
            bg_rect = text_rect.inflate(8, 4)
            pygame.draw.rect(self.screen, (20, 25, 35, 200), bg_rect, border_radius=4)
            self.screen.blit(text, text_rect)
            
            if math.hypot(mouse_pos[0] - pos[0], mouse_pos[1] - pos[1]) < radius + 5:
                pygame.draw.circle(self.screen, (255, 255, 255), (int(pos[0]), int(pos[1])), radius + 4, 2)

    def draw_vehicles(self):
        flash = (pygame.time.get_ticks() // 150) % 2 == 0
        
        for v in self.sim.vehicles:
            x, y = v.pos_x, v.pos_y
            
            angle = 0
            if v.next_node and v.current_node in self.sim.graph.G.nodes and v.next_node in self.sim.graph.G.nodes:
                pos_u = self.sim.graph.G.nodes[v.current_node]['pos']
                pos_v = self.sim.graph.G.nodes[v.next_node]['pos']
                dx = pos_v[0] - pos_u[0]
                dy = pos_v[1] - pos_u[1]
                angle = math.degrees(math.atan2(-dy, dx))
            
            surf_key = v.v_type
            if v.v_type == "Emergency":
                surf_key = "Emergency_on" if flash else "Emergency_off"
                
            base_surf = self.v_surfs[surf_key]
            base_shadow = self.v_shadows[surf_key]
            
            # Rotate surfaces
            rotated_surf = pygame.transform.rotate(base_surf, angle)
            rot_rect = rotated_surf.get_rect(center=(int(x), int(y)))
            rotated_shadow = pygame.transform.rotate(base_shadow, angle)
            
            self.screen.blit(rotated_shadow, (rot_rect.x + 2, rot_rect.y + 2))
            self.screen.blit(rotated_surf, rot_rect)

    def draw_chart(self, x, y, width, height):
        pygame.draw.rect(self.screen, (20, 24, 34), (x, y, width, height), border_radius=5)
        pygame.draw.rect(self.screen, self.c_panel_border, (x, y, width, height), 1, border_radius=5)
        
        history = self.sim.stats.get("history", [])
        if len(history) < 2:
            text = self.get_text_surface("Not enough data", self.font_small, self.c_text_muted)
            self.screen.blit(text, (x + width//2 - 40, y + height//2 - 10))
            return
            
        max_veh = max([h[1] for h in history] + [1])
        
        points_veh = []
        points_cong = []
        
        for i, h in enumerate(history):
            px = x + (i / max(1, len(history)-1)) * width
            py_veh = y + height - (h[1] / max_veh * height * 0.9)
            points_veh.append((px, py_veh))
            py_cong = y + height - (min(1.0, h[2]) * height * 0.9)
            points_cong.append((px, py_cong))
            
        if len(points_veh) > 1:
            pygame.draw.lines(self.screen, (52, 152, 219), False, points_veh, 2)
        if len(points_cong) > 1:
            pygame.draw.lines(self.screen, (230, 126, 34), False, points_cong, 2)
            
        v_leg = self.get_text_surface("Vehicles", self.font_small, (52, 152, 219))
        c_leg = self.get_text_surface("Congestion", self.font_small, (230, 126, 34))
        self.screen.blit(v_leg, (x + 10, y + 5))
        self.screen.blit(c_leg, (x + width - 70, y + 5))

    def draw_popup(self):
        if not self.selected_node: return
        
        node = self.selected_node
        data = self.sim.graph.G.nodes[node]
        pos = data['pos']
        name = data.get('name', node)
        
        out_edges = list(self.sim.graph.G.out_edges(node, data=True))
        in_edges = list(self.sim.graph.G.in_edges(node, data=True))
        vehicles_nearby = sum(1 for v in self.sim.vehicles if v.current_node == node or v.next_node == node)
        
        pop_w = 200
        pop_h = 130
        pop_x = min(pos[0] + 15, self.width - pop_w - 10)
        pop_y = min(pos[1] + 15, self.height - pop_h - 10)
        
        rect = pygame.Rect(pop_x, pop_y, pop_w, pop_h)
        shadow_rect = rect.copy()
        shadow_rect.x += 5
        shadow_rect.y += 5
        pygame.draw.rect(self.screen, (10, 10, 15, 180), shadow_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.c_panel, rect, border_radius=8)
        pygame.draw.rect(self.screen, self.c_panel_border, rect, 2, border_radius=8)
        
        avg_traf = sum(d.get('traffic_density', 0.0) for _, _, d in out_edges) / max(1, len(out_edges))
        status_col = self.c_road_free if avg_traf < 0.3 else (self.c_road_busy if avg_traf < 0.7 else self.c_road_jammed)
        
        texts = [
            (self.font_medium, f"Hub: {name}", self.c_text),
            (self.font_small, f"Connections: {len(out_edges)} out, {len(in_edges)} in", self.c_text_muted),
            (self.font_small, f"Vehicles Nearby: {vehicles_nearby}", (241, 196, 15)),
            (self.font_small, f"Outbound Traffic: {avg_traf*100:.0f}%", status_col)
        ]
        
        y_offset = pop_y + 10
        for font, txt, col in texts:
            # We don't cache popup variable texts to avoid memory leak
            surf = self.get_text_surface(txt, font, col, use_cache=False)
            self.screen.blit(surf, (pop_x + 15, y_offset))
            y_offset += 25

    def draw_ui(self):
        pygame.draw.rect(self.screen, self.c_panel, (0, 0, self.width, 70))
        pygame.draw.line(self.screen, self.c_panel_border, (0, 70), (self.width, 70), 2)
        
        title = self.get_text_surface("SMART CITY TRAFFIC AI SIMULATOR", self.font_title, self.c_text)
        subtitle = self.get_text_surface("Dynamic Routing & Urban Mobility System", self.font_subtitle, self.c_text_muted)
        self.screen.blit(title, (30, 10))
        self.screen.blit(subtitle, (32, 45))
        
        mode_text = self.get_text_surface(f"Mode: {self.sim.mode}", self.font_medium, (52, 152, 219), use_cache=False)
        algo_text = self.get_text_surface(f"Algorithm: {self.sim.algorithm.upper()}", self.font_medium, (155, 89, 182), use_cache=False)
        
        pres_str = "PRESENTATION MODE [P]" if self.sim.presentation_mode else "Normal Mode [P]"
        pres_col = (241, 196, 15) if self.sim.presentation_mode else self.c_text_muted
        pres_text = self.get_text_surface(pres_str, self.font_medium, pres_col, use_cache=False)
        
        self.screen.blit(mode_text, (600, 25))
        self.screen.blit(algo_text, (750, 25))
        self.screen.blit(pres_text, (950, 25))
        
        pygame.draw.rect(self.screen, self.c_panel, (0, 70, 220, self.height - 70))
        pygame.draw.line(self.screen, self.c_panel_border, (220, 70), (220, self.height), 2)
        
        for btn in self.buttons:
            btn.draw(self.screen, self.get_text_surface)
            
        panel_w = 260
        rx = self.width - panel_w
        pygame.draw.rect(self.screen, self.c_panel, (rx, 70, panel_w, self.height - 70))
        pygame.draw.line(self.screen, self.c_panel_border, (rx, 70), (rx, self.height), 2)
        
        stats = [
            ("LIVE STATISTICS", "", self.font_large, self.c_text),
            ("FPS", f"{self.clock.get_fps():.1f}", self.font_medium, self.c_text_muted),
            ("Active Vehicles", f"{len(self.sim.vehicles)}", self.font_medium, (46, 204, 113)),
            ("Total Spawned", f"{self.sim.stats['total_spawned']}", self.font_medium, self.c_text),
            ("Arrived safely", f"{self.sim.stats['arrived']}", self.font_medium, self.c_text),
            ("Reroutes executed", f"{self.sim.stats['reroutes']}", self.font_medium, (241, 196, 15)),
            ("Avg Travel Time", f"{self.sim.stats['avg_travel_time']:.1f} ticks", self.font_medium, self.c_text),
            ("Blocked Roads", f"{self.sim.stats['blocked_roads']}", self.font_medium, (231, 76, 60)),
            ("Active Events", f"{len(self.sim.event_manager.active_events)}", self.font_medium, (230, 126, 34))
        ]
        
        y_offset = 90
        for label, val, font, color in stats:
            if val == "":
                text = self.get_text_surface(label, font, color)
                self.screen.blit(text, (rx + 20, y_offset))
                y_offset += 40
            else:
                text_lbl = self.get_text_surface(label + ":", font, self.c_text_muted)
                text_val = self.get_text_surface(val, font, color, use_cache=False)
                self.screen.blit(text_lbl, (rx + 20, y_offset))
                self.screen.blit(text_val, (rx + panel_w - text_val.get_width() - 20, y_offset))
                y_offset += 32
                
        self.draw_chart(rx + 15, y_offset + 20, panel_w - 30, 150)

    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.buttons:
            btn.check_hover(mouse_pos)
            
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    self.sim.presentation_mode = not self.sim.presentation_mode
                
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked_node = None
                for node, data in self.sim.graph.G.nodes(data=True):
                    pos = data['pos']
                    if math.hypot(mouse_pos[0] - pos[0], mouse_pos[1] - pos[1]) < 15:
                        clicked_node = node
                        break
                self.selected_node = clicked_node
                
                if self.btn_pause.is_clicked(event):
                    self.paused = not self.paused
                if self.btn_add_veh.is_clicked(event):
                    self.sim.spawn_vehicle()
                if self.btn_accident.is_clicked(event):
                    self.sim.trigger_manual_event("accident")
                if self.btn_traffic.is_clicked(event):
                    self.sim.trigger_manual_event("jam")
                if self.btn_emergency.is_clicked(event):
                    self.sim.trigger_emergency_event()
                if self.btn_algo.is_clicked(event):
                    self.sim.algorithm = "astar" if self.sim.algorithm == "dijkstra" else "dijkstra"
                if self.btn_mode.is_clicked(event):
                    modes = ["Normal", "Dynamic", "Emergency"]
                    idx = modes.index(self.sim.mode)
                    self.sim.mode = modes[(idx + 1) % len(modes)]

    def run(self):
        while True:
            # Calculate delta time. Target 60 FPS.
            # clock.tick returns milliseconds since last call.
            # dt is scaled so that at 60 FPS, dt is exactly 1.0.
            # If FPS drops to 30, dt will be 2.0, meaning vehicles move twice as fast per frame.
            dt_ms = self.clock.tick(self.fps)
            dt = (dt_ms / 1000.0) * 60.0
            
            # Cap dt to avoid large jumps if window is dragged or game lags badly
            dt = min(dt, 3.0)

            self.handle_events()
            
            if not self.paused:
                self.sim.tick(dt)
                
            self.screen.fill(self.c_bg)
            
            self.draw_graph()
            self.draw_vehicles()
            self.draw_ui()
            self.draw_popup()
            
            pygame.display.flip()
