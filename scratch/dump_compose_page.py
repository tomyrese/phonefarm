import uiautomator2 as u2
import sys
import io

# Set encoding to UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def dump_clickable():
    d = u2.connect("R58R63QRD5J")
    xml_str = d.dump_hierarchy()
    with open("scratch/compose_dump.xml", "w", encoding="utf-8") as f:
        f.write(xml_str)
    print("Dumped hierarchy to scratch/compose_dump.xml")
    
    print("\nClickable elements on screen:")
    for node in d(clickable=True):
        info = node.info
        text = info.get("text")
        desc = info.get("contentDescription")
        cls = info.get("className")
        rid = info.get("resourceName")
        b = node.bounds()
        w, h = b[2]-b[0], b[3]-b[1]
        print(f"Text: '{text}', Desc: '{desc}', Class: '{cls}', ID: '{rid}', Bounds: {b}, Size: {w}x{h}")

if __name__ == "__main__":
    dump_clickable()
