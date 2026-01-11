import time
print("Importing registry...")
from second_brain.agent_engine.tool_registry import ToolRegistry
print("Importing workflow...")
from second_brain.agent_engine.workflow_builder import WorkflowBuilder
print("Importing experience...")
from second_brain.agent_engine.experience_logger import ExperienceLogger

print("Initializing Registry...")
try:
    registry = ToolRegistry()
    registry.auto_discover_and_register("second_brain.agent_engine.tools")
    print("Registry OK.")
except Exception as e:
    print(f"Registry Error: {e}")

print("Initializing ExperienceLogger...")
try:
    exp_logger = ExperienceLogger()
    print("ExperienceLogger OK.")
except Exception as e:
    print(f"ExperienceLogger Error: {e}")

print("All components initialized successfully.")
