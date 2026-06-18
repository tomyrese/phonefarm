import uiautomator2 as u2
import time
import subprocess

def test_click():
    d = u2.connect("R58R63QRD5J")
    print("Clicking write box at (363, 974)...")
    d.click(363, 974)
    print("Waiting 5 seconds...")
    time.sleep(5.0)
    d.screenshot("scratch/screen_after_click.png")
    print("Saved screenshot after click to scratch/screen_after_click.png")
    
    # Dump hierarchy to see if screen changed
    xml_str = d.dump_hierarchy()
    with open("scratch/screen_after_click.xml", "w", encoding="utf-8") as f:
        f.write(xml_str)
    print("Saved hierarchy after click to scratch/screen_after_click.xml")

if __name__ == "__main__":
    test_click()
