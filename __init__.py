import glob
import importlib
import os

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

currentpath = os.path.dirname(__file__)
nodes_folder = os.path.join(currentpath, "nodes")

for module_path in glob.glob(os.path.join(nodes_folder, "**", "*.py"), recursive=True):
    if os.path.basename(module_path) == "__init__.py":
        continue
    relative_path = os.path.relpath(module_path, nodes_folder)
    module_name_without_ext = os.path.splitext(relative_path)[0]
    module_name = '.nodes.' + module_name_without_ext.replace(os.sep, '.')

    try:
        imported_module = importlib.import_module(module_name, __name__)
        if hasattr(imported_module, "NODE_CLASS_MAPPINGS"):
            NODE_CLASS_MAPPINGS.update(imported_module.NODE_CLASS_MAPPINGS)
        
        if hasattr(imported_module, "NODE_DISPLAY_NAME_MAPPINGS"):
            NODE_DISPLAY_NAME_MAPPINGS.update(imported_module.NODE_DISPLAY_NAME_MAPPINGS)

    except ImportError as e:
        print(f"Warning: Could not import module {module_name}: {e}")
    except Exception as e:
        print(f"An unexpected error occurred while processing module {module_name}: {e}")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]