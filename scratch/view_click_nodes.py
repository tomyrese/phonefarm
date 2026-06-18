import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def analyze_compose_screen():
    tree = ET.parse("scratch/screen_after_click.xml")
    root = tree.getroot()
    
    print("ALL CLICKABLE NODES ON COMPOSE SCREEN:")
    def recurse(node):
        clickable = node.attrib.get("clickable", "false") == "true"
        if clickable:
            text = node.attrib.get("text", "")
            desc = node.attrib.get("content-desc", "")
            cls = node.attrib.get("class", "")
            bounds = node.attrib.get("bounds", "")
            rid = node.attrib.get("resource-id", "")
            print(f"Class: {cls}, ID: {rid}, Text: '{text}', Desc: '{desc}', Bounds: {bounds}")
        for child in node:
            recurse(child)
            
    recurse(root)

if __name__ == "__main__":
    analyze_compose_screen()
