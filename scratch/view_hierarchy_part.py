import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def view_part():
    tree = ET.parse("scratch/compose_dump.xml")
    root = tree.getroot()
    
    print("Nodes inside [0,137][720,792]:")
    def recurse(node, depth=0):
        bounds = node.attrib.get("bounds", "[0,0][0,0]")
        # Parse bounds
        import re
        matches = re.findall(r'\d+', bounds)
        if len(matches) == 4:
            x1, y1, x2, y2 = [int(x) for x in matches]
            # Check if this node is inside or overlaps with [0,137][720,792]
            if y1 >= 135 and y2 <= 800:
                text = node.attrib.get("text", "")
                desc = node.attrib.get("content-desc", "")
                cls = node.attrib.get("class", "")
                rid = node.attrib.get("resource-id", "")
                clickable = node.attrib.get("clickable", "")
                indent = "  " * depth
                print(f"{indent}Class: {cls}, ID: {rid}, Clickable: {clickable}, Text: '{text}', Desc: '{desc}', Bounds: {bounds}")
        for child in node:
            recurse(child, depth + 1)
            
    recurse(root)

if __name__ == "__main__":
    view_part()
