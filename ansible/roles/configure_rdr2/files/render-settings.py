"""Render the selected fields of a game-generated RDR2 settings file."""
import json
import sys
import xml.etree.ElementTree as ET

tree = ET.parse(sys.argv[1])
for section, settings in json.load(sys.stdin).items():
    for name, value in settings.items():
        element = tree.find(f"{section}/{name}")
        if element is None:
            sys.exit(f"Missing RDR2 setting: {section}/{name}")
        if "value" in element.attrib:
            element.set("value", str(value))
        else:
            element.text = str(value)
tree.write(sys.stdout.buffer, encoding="UTF-8", xml_declaration=True)
