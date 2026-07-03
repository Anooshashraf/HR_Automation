import pyautogui
import pyperclip
import pandas as pd
import time
import os
import json
import re

CSV_FILE = "C:/Users/anosha/Desktop/HR-QA_Invitation/CONFIDENTIAL_QA_Analyst_(CCTV_-_Surveillance)_candidates.csv"
START_FROM = 1
PROGRESS_FILE = "send_progress.json"
TEST_MODE = False
YOUR_NUMBER = "+92 310 8486366"

# --- Template images for detecting popup / chat state (no OCR, pure image match) ---
# Capture these once with the Windows Snipping Tool and save in the script folder.
INVALID_POPUP_TEMPLATE = "invalid_popup.png"   # crop of the "number not on WhatsApp" dialog
CHAT_OPEN_TEMPLATE = "chat_open.png"           # crop of something only visible in an open chat
                                                # (e.g. the attach/paperclip icon area)

CHAT_OPEN_WAIT = 0.4        # brief pause after firing the deep link before we start polling
TEMPLATE_MATCH_TIMEOUT = 2  # max seconds to keep polling for popup/chat-open before giving up
POLL_INTERVAL = 0.2

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3


def load_progress():
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"last_completed": 0}


def save_progress(idx):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump({"last_completed": idx}, f, indent=2)


def copy_text(text):
    pyperclip.copy(text)
    time.sleep(0.3)


def clean_and_validate_number(raw_number):
    cleaned = re.sub(r'[^\d+]', '', raw_number)
    if not cleaned.startswith('+'):
        if cleaned.startswith('0'):
            cleaned = '+92' + cleaned[1:]
        else:
            cleaned = '+92' + cleaned
    if re.match(r'\+92[3-9]\d{9}$', cleaned):
        return cleaned, True
    else:
        return cleaned, False


def open_chat_direct(phone_e164):
    """Open a WhatsApp chat directly via the whatsapp:// URI handler.
    No search, no arrow keys — WhatsApp resolves the exact number itself."""
    digits_only = phone_e164.replace('+', '')
    uri = f"whatsapp://send?phone={digits_only}"
    os.startfile(uri)
    time.sleep(CHAT_OPEN_WAIT)


def locate_template(template_path):
    """Return True if the template image is currently visible on screen.
    No OpenCV, no confidence param — uses Pillow-based exact/grayscale
    matching only, which ships with pyautogui already."""
    if not os.path.exists(template_path):
        return None  # template not captured yet — caller should treat as "unknown"
    try:
        loc = pyautogui.locateOnScreen(template_path, grayscale=True)
        return loc is not None
    except pyautogui.ImageNotFoundException:
        return False
    except Exception as e:
        print(f"    (template match error on {template_path}: {e})")
        return False


def wait_for_state():
    """Poll the screen until we see either the invalid-number popup or an open chat.
    Returns one of: 'invalid', 'open', 'unknown' (timed out without a clear signal)."""
    elapsed = 0.0
    while elapsed < TEMPLATE_MATCH_TIMEOUT:
        if locate_template(INVALID_POPUP_TEMPLATE):
            return 'invalid'
        if locate_template(CHAT_OPEN_TEMPLATE):
            return 'open'
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
    return 'unknown'


def dismiss_invalid_popup():
    # OK button responds to Enter immediately in testing.
    pyautogui.press('enter')
    time.sleep(0.4)


def focus_input_box():
    w, h = pyautogui.size()
    pyautogui.click(w // 2, h - 80)
    time.sleep(0.5)


def send_message(message):
    copy_text(message)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.3)
    pyautogui.press('enter')
    time.sleep(0.8)


def main():
    print("=" * 60)
    print("  WhatsApp Interview Invitation Automation (Deep-Link Version)")
    print("=" * 60)

    if not (os.path.exists(INVALID_POPUP_TEMPLATE) and os.path.exists(CHAT_OPEN_TEMPLATE)):
        print("⚠️  WARNING: One or both template images are missing:")
        print(f"    - {INVALID_POPUP_TEMPLATE}: {'found' if os.path.exists(INVALID_POPUP_TEMPLATE) else 'MISSING'}")
        print(f"    - {CHAT_OPEN_TEMPLATE}: {'found' if os.path.exists(CHAT_OPEN_TEMPLATE) else 'MISSING'}")
        print("    Without both, the script can't reliably tell open chats from invalid numbers.")
        print("    Rows will be marked 'Uncertain' until you capture these screenshots.")
        input("    Press Enter to continue anyway, or Ctrl+C to stop and capture them first...")

    progress = load_progress()
    last_completed = progress.get("last_completed", 0)

    df = pd.read_csv(CSV_FILE, encoding='latin1')
    if 'Status' not in df.columns:
        df['Status'] = ''

    df = df[df['phone'].notna()].reset_index(drop=True)
    df = df.drop_duplicates(subset=['phone']).reset_index(drop=True)
    print(f"✅ Found {len(df)} unique candidates before validation.")

    valid_indices = []
    for idx, row in df.iterrows():
        raw = str(row['phone']).strip()
        cleaned, valid = clean_and_validate_number(raw)
        if valid:
            valid_indices.append(idx)
        else:
            df.at[idx, 'Status'] = 'Invalid'
            print(f"⚠️ Skipping invalid number: {raw} → cleaned: {cleaned}")

    df = df.loc[valid_indices].reset_index(drop=True)
    print(f"✅ After validation: {len(df)} valid candidates.")

    if START_FROM > 1:
        start_idx = START_FROM
    elif last_completed > 0 and last_completed < len(df):
        resume = input(f"📌 Resume from #{last_completed+1}? (y/n): ").strip().lower()
        start_idx = last_completed + 1 if resume == 'y' else 1
    else:
        start_idx = 1

    print(f"\n📊 Processing from #{start_idx} to #{len(df)}")

    if TEST_MODE:
        print("\n🧪 TEST MODE – sending to your own number.")
        df = df.head(3)
        start_idx = 1

    print("\n" + "─" * 60)
    print("INSTRUCTIONS: Keep WhatsApp installed and closed or open, deep links will bring it forward.")
    print("─" * 60)
    input("Press Enter to start...")

    print("\nStarting shortly — don't touch mouse/keyboard once it begins.")
    for i in range(5, 0, -1):
        print(f"  Starting in {i}...", end="\r")
        time.sleep(1)
    print("\nGO!\n")

    sent = failed = skipped = uncertain = 0
    idx = start_idx - 1

    for idx in range(start_idx - 1, len(df)):
        row_index = df.index[idx]
        candidate_number = str(df.at[row_index, 'phone']).strip()
        invitation = str(df.at[row_index, 'Caption']).strip()

        candidate_number, valid = clean_and_validate_number(candidate_number)
        if not valid:
            df.at[row_index, 'Status'] = 'Invalid'
            df.to_csv(CSV_FILE, index=False, encoding='latin1')
            failed += 1
            continue

        target_number = YOUR_NUMBER if TEST_MODE else candidate_number
        print(f"\n[{idx+1}/{len(df)}] Processing {target_number}")

        try:
            open_chat_direct(target_number)
            state = wait_for_state()

            if state == 'invalid':
                print(f"  ⏭️ {target_number} is not on WhatsApp — skipping")
                df.at[row_index, 'Status'] = 'Not on WhatsApp'
                dismiss_invalid_popup()
                skipped += 1

            elif state == 'open':
                focus_input_box()
                send_message(invitation)
                print(f"  ✅ Invitation sent to {target_number}")
                df.at[row_index, 'Status'] = 'Sent'
                save_progress(idx + 1)
                sent += 1

            else:  # unknown — don't guess, flag for manual check
                print(f"  ❓ Could not confirm chat state for {target_number} — marking Uncertain")
                df.at[row_index, 'Status'] = 'Uncertain - check manually'
                uncertain += 1

            time.sleep(0.5)

        except pyautogui.FailSafeException:
            print(f"\n🛑 ABORTED at candidate #{idx+1}")
            save_progress(idx)
            df.to_csv(CSV_FILE, index=False, encoding='latin1')
            break
        except KeyboardInterrupt:
            print(f"\n🛑 ABORTED at candidate #{idx+1}")
            save_progress(idx)
            df.to_csv(CSV_FILE, index=False, encoding='latin1')
            break
        except Exception as e:
            print(f"  ❌ Error: {e}")
            df.at[row_index, 'Status'] = 'Error'
            failed += 1
            df.to_csv(CSV_FILE, index=False, encoding='latin1')
            continue

        df.to_csv(CSV_FILE, index=False, encoding='latin1')

    print("\n" + "=" * 60)
    print(f"✅ Sent      : {sent}")
    print(f"⏭️ Skipped   : {skipped} (not on WhatsApp)")
    print(f"❓ Uncertain : {uncertain}")
    print(f"❌ Failed    : {failed}")
    print(f"📊 From      : #{start_idx} to #{idx+1} of {len(df)}")
    if TEST_MODE:
        print("🧪 Test mode – no actual candidate messages were sent.")
    else:
        print("📱 Check WhatsApp for delivered messages, and the CSV Status column for details.")
    print("=" * 60)
    input("Press Enter to exit...")


if __name__ == "__main__":
    main()