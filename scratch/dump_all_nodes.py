import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def dump_all():
    tree = ET.parse("scratch/compose_dump.xml")
    root = tree.getroot()
    
    print("All elements in hierarchy:")
    def recurse(node, depth=0):
        text = node.attrib.get("text", "")
        desc = node.attrib.get("content-desc", "")
        cls = node.attrib.get("class", "")
        bounds = node.attrib.get("bounds", "")
        rid = node.attrib.get("resource-id", "")
        clickable = node.attrib.get("clickable", "false")
        
        # Print if there is any attribute of interest
        indent = "  " * depth
        print(f"{indent}Class: {cls}, ID: {rid}, Clickable: {clickable}, Text: '{text}', Desc: '{desc}', Bounds: {bounds}")
        for child in node:
            recurse(child, depth + 1)
            
    recurse(root)

if __name__ == "__main__":
    dump_all()
