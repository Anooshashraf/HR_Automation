import pyautogui
import pyperclip
import pandas as pd
import time
import os
import json
import re

CSV_FILE = "CONFIDENTIAL_QA_Analyst_(CCTV_-_Surveillance)_candidates.csv"
PROGRESS_FILE = "send_progress.json"
YOUR_NUMBER = "+92 310 8486366"

# --- Template images for detecting popup / chat state ---
INVALID_POPUP_TEMPLATE = "invalid_popup.png"
CHAT_OPEN_TEMPLATE = "chat_open.png"

CHAT_OPEN_WAIT = 0.4        
TEMPLATE_MATCH_TIMEOUT = 2  
POLL_INTERVAL = 0.2
MESSAGE_LIMIT = 50          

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
    digits_only = phone_e164.replace('+', '')
    uri = f"whatsapp://send?phone={digits_only}"
    os.startfile(uri)
    time.sleep(CHAT_OPEN_WAIT)

def locate_template(template_path):
    if not os.path.exists(template_path):
        return None 
    try:
        loc = pyautogui.locateOnScreen(template_path, grayscale=True)
        return loc is not None
    except pyautogui.ImageNotFoundException:
        return False
    except Exception as e:
        print(f"    (template match error on {template_path}: {e})")
        return False

def wait_for_state():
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

def save_csv_direct(df):
    """Save directly to the main CSV file. If locked, show error and stop."""
    try:
        df.to_csv(CSV_FILE, index=False, encoding='latin1')
        return True
    except PermissionError:
        print("\n❌ ERROR: The CSV file is currently open in another program (Excel/Notepad).")
        print("   Please CLOSE the CSV file and run the script again.")
        return False

def main():
    print("=" * 60)
    print("  WhatsApp Interview Invitation Automation (Direct CSV Save)")
    print("=" * 60)

    # --- READ CSV ---
    df = pd.read_csv(CSV_FILE, encoding='latin1')
    if 'Status' not in df.columns:
        df['Status'] = ''

    # --- CLEAN & VALIDATE (DO NOT REMOVE DUPLICATES) ---
    df = df[df['phone'].notna()].reset_index(drop=True)
    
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
    print(f"✅ Found {len(df)} valid candidates.")

    # --- RESUME INPUT ---
    start_input = input(f"\n📌 Where do you want to resume from? (Enter a number, or press Enter to start from 1): ").strip()
    if start_input == "":
        start_idx = 1
    else:
        try:
            start_idx = int(start_input)
            if start_idx < 1:
                start_idx = 1
            elif start_idx > len(df):
                start_idx = 1
        except ValueError:
            start_idx = 1

    print(f"✅ Starting from candidate #{start_idx}")

    # --- LIMIT CALC ---
    target_limit = (start_idx - 1) + MESSAGE_LIMIT
    if target_limit > len(df):
        target_limit = len(df)
    print(f"\n🎯 This session will stop after reaching #{target_limit} total sent messages.")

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

    for idx in range(start_idx - 1, len(df)):
        row_index = df.index[idx]
        candidate_number = str(df.at[row_index, 'phone']).strip()
        invitation = str(df.at[row_index, 'Caption']).strip()

        candidate_number, valid = clean_and_validate_number(candidate_number)
        if not valid:
            df.at[row_index, 'Status'] = 'Invalid'
            save_csv_direct(df)
            failed += 1
            continue

        print(f"\n[{idx+1}/{len(df)}] Processing {candidate_number}")

        try:
            open_chat_direct(candidate_number)
            state = wait_for_state()

            if state == 'invalid':
                print(f"  ⏭️ {candidate_number} is not on WhatsApp — skipping")
                df.at[row_index, 'Status'] = 'Not on WhatsApp'
                dismiss_invalid_popup()
                skipped += 1

            elif state == 'open':
                focus_input_box()
                send_message(invitation)
                print(f"  ✅ Invitation sent to {candidate_number}")
                df.at[row_index, 'Status'] = 'Sent'
                save_progress(idx + 1)
                sent += 1

            else:  
                print(f"  ❓ Could not confirm chat state for {candidate_number} — marking Not on WhatsApp")
                df.at[row_index, 'Status'] = 'Not on WhatsApp'
                uncertain += 1

            # ===== LIMIT CHECK =====
            if idx + 1 >= target_limit:
                print("\n" + "=" * 60)
                print(f"🚨 LIMIT REACHED: {MESSAGE_LIMIT} messages sent in this session!")
                print("   Stopping to protect your account.")
                print("=" * 60)
                
                save_progress(idx + 1)
                save_csv_direct(df)
                
                pyautogui.alert(
                    text=f"🚨 {MESSAGE_LIMIT} messages have been sent.\n\n"
                         f"Please LOG OUT and log in with a NEW ACCOUNT.\n\n"
                         f"Restart the script. When asked, enter {idx + 2} to resume.",
                    title="Account Limit Reached"
                )
                return  

            time.sleep(0.5)

        except pyautogui.FailSafeException:
            print(f"\n🛑 ABORTED at candidate #{idx+1}")
            save_progress(idx)
            save_csv_direct(df)
            break
        except KeyboardInterrupt:
            print(f"\n🛑 ABORTED at candidate #{idx+1}")
            save_progress(idx)
            save_csv_direct(df)
            break
        except Exception as e:
            print(f"  ❌ Error: {e}")
            df.at[row_index, 'Status'] = 'Error'
            failed += 1
            save_csv_direct(df)
            continue

        save_csv_direct(df)

    print("\n" + "=" * 60)
    print(f"✅ Sent      : {sent}")
    print(f"⏭️ Skipped   : {skipped} (not on WhatsApp)")
    print(f"❓ Uncertain : {uncertain}")
    print(f"❌ Failed    : {failed}")
    print(f"📊 From      : #{start_idx} to #{idx+1} of {len(df)}")
    print("=" * 60)
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()