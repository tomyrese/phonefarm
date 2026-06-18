import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def parse_xml():
    tree = ET.parse("scratch/compose_dump.xml")
    root = tree.getroot()
    
    print("Nodes with text or content-desc:")
    def recurse(node):
        text = node.attrib.get("text", "")
        desc = node.attrib.get("content-desc", "")
        if text or desc:
            print(f"Class: {node.attrib.get('class')}, Text: '{text}', Desc: '{desc}', Bounds: {node.attrib.get('bounds')}")
        for child in node:
            recurse(child)
            
    recurse(root)

if __name__ == "__main__":
    parse_xml()
