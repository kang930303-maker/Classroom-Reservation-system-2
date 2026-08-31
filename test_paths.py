import os
import sys

# Test path resolution in frozen vs non-frozen
def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", relative_path))

print("Resource path test:", get_resource_path("app/templates"))
