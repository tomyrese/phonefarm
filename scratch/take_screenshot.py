import uiautomator2 as u2

def take_screenshot():
    d = u2.connect("R58R63QRD5J")
    d.screenshot("scratch/screen.png")
    print("Screenshot saved to scratch/screen.png")

if __name__ == "__main__":
    take_screenshot()
