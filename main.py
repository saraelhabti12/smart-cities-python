import os
import sys

# Ensure the src directory is in the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.simulator import Simulator
from src.visual import Visualizer

def main():
    config_path = os.path.join(os.path.dirname(__file__), "config", "city.json")
    
    if not os.path.exists(config_path):
        print(f"Error: Config file not found at {config_path}")
        sys.exit(1)
        
    print("Starting Smart City Routing Simulator...")
    simulator = Simulator(config_path)
    visualizer = Visualizer(simulator)
    
    try:
        visualizer.run()
    except KeyboardInterrupt:
        print("\nSimulation stopped by user.")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()

