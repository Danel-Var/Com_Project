
# =========================================
# Imports and defines
# =========================================

import os
import xml.etree.ElementTree as ET

# =========================================
# Classes and functions
# =========================================

def xml_parser(path):
    """Load an XML config into a nested dict of strings, one dict per XML section."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Config XML path is not valid -> ({path})")
    tree = ET.parse(path)
    root = tree.getroot()
    parameters = {}
    parse_tree(root, parameters)
    return parameters[root.tag]

def parse_tree(xml_root, root_parameters):
    """Recursively turn an XML node into a dict entry of its parent (leaves are stripped strings)."""
    parameters = {}
    for node in xml_root:
        if len(list(node)) > 0:
            parse_tree(node, parameters)
        else:
            parameters[node.tag.strip()] = node.text.strip()
    if len(parameters) > 0:
        root_parameters[xml_root.tag.strip()] = parameters

def get_bool(text):
    """Read a true / false config value."""
    value = text.strip().lower()
    if value not in ("true", "false"):
        raise ValueError(f"Config value must be true or false, got ({text})")
    return value == "true"

def get_float_list(text):
    """Read a comma separated config value as a list of floats."""
    values = []
    for item in text.split(","):
        values.append(float(item))
    return values

def get_float_dict(section):
    """Read a whole config section whose values are all numbers."""
    values = {}
    for key, text in section.items():
        values[key] = float(text)
    return values
