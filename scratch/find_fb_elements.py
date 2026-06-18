import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def find_elements():
    tree = ET.parse("scratch/compose_dump.xml")
    root = tree.getroot()
    
    print("ALL NODES IN XML:")
    def recurse(node):
        text = node.attrib.get("text", "")
        desc = node.attrib.get("content-desc", "")
        cls = node.attrib.get("class", "")
        bounds = node.attrib.get("bounds", "")
        rid = node.attrib.get("resource-id", "")
        clickable = node.attrib.get("clickable", "false")
        
        # Print all nodes that are not system bar or navbar
        # system bar is usually bounds like [0,0][720,45] or similar, navbar is [0,1510][720,1600]
        b_str = bounds.replace("][", ",").replace("[", "").replace("]", "")
        parts = b_str.split(",")
        if len(parts) == 4:
            y1 = int(parts[1])
            y2 = int(parts[3])
            # Filter out status bar (y1 < 45) and nav bar (y1 > 1500)
            if y1 >= 45 and y2 <= 1510:
                print(f"Class: {cls}, ID: {rid}, Clickable: {clickable}, Text: '{text}', Desc: '{desc}', Bounds: {bounds}")
        for child in node:
            recurse(child)
            
    recurse(root)

if __name__ == "__main__":
    find_elements()
