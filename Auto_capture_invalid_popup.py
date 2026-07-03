import pyautogui
import os
import time

"""
Fully automatic — just run this. It will:
1. Trigger the "not on WhatsApp" popup itself using a fake number.
2. Wait for it to appear.
3. Screenshot just the OK button and save it as invalid_popup.png.

Move your mouse to the CENTER of the screen before running this
(not the top-left corner) so the fail-safe doesn't trigger.
"""

FAKE_NUMBER = "923000000000"
LEFT, TOP, RIGHT, BOTTOM = 1113, 535, 1181, 569  # the OK button, from your screenshot

print("Make sure your mouse is away from the top-left corner.")
print("Firing the popup in 3 seconds...")
time.sleep(3)

os.startfile(f"whatsapp://send?phone={FAKE_NUMBER}")
time.sleep(2)  # give the popup time to render

region = (LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP)
shot = pyautogui.screenshot(region=region)
shot.save("invalid_popup.png")
print("Saved invalid_popup.png")

# Dismiss the popup so it doesn't sit open afterward
pyautogui.press('enter')

print("\nNow open invalid_popup.png (in this folder) and check:")
print("  - it should show just the small black 'OK' button, nothing else")
print("  - if it looks wrong (empty, or shows something else), the coordinates")
print("    need adjusting — let me know what you see and I'll fix them")