import pyautogui
import time

"""
Use this INSTEAD of Snipping Tool to capture invalid_popup.png and chat_open.png.
Capturing with pyautogui's own screenshot function guarantees the template is in
the exact same pixel/color space that locateOnScreen() will search against later,
which sidesteps Windows display-scaling mismatches entirely.

HOW TO USE:
1. First, run the "find coordinates" section below to hover your mouse over the
   top-left and bottom-right corners of the region you want to capture, and note
   the printed (x, y) values.
2. Fill in the box coordinates for each template below.
3. Get WhatsApp into the right state (invalid-number popup showing, or a real
   chat open), then run this script to save the crop.
"""

MODE = "find_coords"  # change to "capture" once you have coordinates

if MODE == "find_coords":
    print("Move your mouse to a corner of the region you want to capture.")
    print("Position will print every second. Press Ctrl+C when done.")
    try:
        while True:
            x, y = pyautogui.position()
            print(f"  Mouse at: ({x}, {y})", end="\r")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nDone.")

elif MODE == "capture":
    # Fill these in using coordinates from find_coords mode above.
    #
    # IMPORTANT: crop ONLY parts that stay identical across every candidate.
    # Do NOT include the message text in invalid_popup.png (it contains the
    # phone number, which is different every time and will never match again).
    # The OK button is a safe, constant target.
    #
    # Measured from the user's 1920x1080 screenshot — verify with find_coords
    # first, window position can shift slightly:
    LEFT, TOP, RIGHT, BOTTOM = 712, 986, 742, 1023  # <-- the OK button
    OUTPUT_FILE = "invalid_popup.png"  # <-- change per template you're capturing

    print(f"Capturing region ({LEFT},{TOP}) to ({RIGHT},{BOTTOM}) in 3 seconds...")
    time.sleep(3)
    region = (LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP)
    shot = pyautogui.screenshot(region=region)
    shot.save(OUTPUT_FILE)
    print(f"Saved {OUTPUT_FILE}")