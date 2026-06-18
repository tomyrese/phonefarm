import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def analyze():
    tree = ET.parse("scratch/compose_dump.xml")
    root = tree.getroot()
    
    print("All Clickable Elements in XML:")
    def recurse(node, depth=0):
        clickable = node.attrib.get("clickable", "false") == "true"
        if clickable:
            text = node.attrib.get("text", "")
            desc = node.attrib.get("content-desc", "")
            cls = node.attrib.get("class", "")
            bounds = node.attrib.get("bounds", "")
            rid = node.attrib.get("resource-id", "")
            print(f"{'  ' * depth}[Clickable] Class: {cls}, ID: {rid}, Text: '{text}', Desc: '{desc}', Bounds: {bounds}")
        for child in node:
            recurse(child, depth + 1)
            
    recurse(root)

if __name__ == "__main__":
    analyze()
