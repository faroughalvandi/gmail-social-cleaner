"""
Gmail Social Tab Cleaner
Delete the latest 100 emails from Gmail's Social tab (Instagram, Twitter, Facebook, etc.)
Shows subject + sender before deletion and confirms real deletion with before/after count.

Requirements: Python 3.6+, only standard library (imaplib, email)
"""

import imaplib
import email
from getpass import getpass

# ====================== CONFIGURATION ======================
EMAIL = input("Your Gmail address: ").strip()
PASSWORD = getpass("Your 16-digit App Password: ")
# ===========================================================

print("\nConnecting to Gmail...")
imap = imaplib.IMAP4_SSL("imap.gmail.com")
imap.login(EMAIL, PASSWORD)

# Try to find the actual [Gmail]/Social folder (works even if language is Persian)
def find_social_folder():
    status, folders = imap.list()
    if status != 'OK':
        return None
    for f in folders:
        folder = f.decode(errors='ignore')
        if 'Social' in folder or 'Social networks' in folder:
            parts = folder.split('"')
            for p in reversed(parts):
                if 'Social' in p or 'Social networks' in p:
                    return p
    return None

social_folder = find_social_folder()

if social_folder:
    print(f"Found Social folder → {social_folder}")
    imap.select(f'"{social_folder}"')
    use_raw_search = False
else:
    print("Social folder not found → using Gmail search filter (category:social)")
    imap.select("INBOX")
    use_raw_search = True

# Count before deletion
if use_raw_search:
    status, data = imap.search(None, 'X-GM-RAW "category:social"')
else:
    status, data = imap.search(None, "ALL")
before_count = len(data[0].split())
print(f"Before deletion → {before_count} emails in Social category\n")

# Get latest 100 IDs
all_ids = data[0].split()
if not all_ids:
    print("No emails found in Social category.")
    imap.logout()
    exit()

latest_100 = all_ids[-100:]

print("Latest 100 Social emails (will be permanently deleted):\n")
for i, msg_id in enumerate(latest_100, 1):
    typ, msg_data = imap.fetch(msg_id, '(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])')
    if typ != 'OK':
        continue
    msg = email.message_from_bytes(msg_data[0][1])

    subject = msg.get("Subject", "(No Subject)")
    decoded = email.header.decode_header(subject)[0]
    subject = decoded[0].decode(decoded[1]) if decoded[1] else str(decoded[0])

    sender = msg.get("From", "Unknown sender").split("<")[0].strip()
    if len(sender) > 50:
        sender = sender[:47] + "..."

    print(f"{i:3}. {subject[:85]:85} | From: {sender}")

print("\n" + "="*92)
print("   WARNING: These 100 emails will be PERMANENTLY DELETED (no Trash)!")
print("="*92)

confirm = input("\nType exactly 'DELETE SOCIAL' to proceed: ")

if confirm == "DELETE SOCIAL":
    ids_str = [mid.decode() for mid in latest_100]
    imap.store(",".join(ids_str), '+FLAGS', '\\Deleted')
    imap.expunge()

    # Confirm deletion with new count
    if use_raw_search:
        status, data = imap.search(None, 'X-GM-RAW "category:social"')
    else:
        status, data = imap.search(None, "ALL")
    after_count = len(data[0].split())

    print("\n" + "✓ SUCCESS!".center(92))
    print(f"   Before: {before_count} emails")
    print(f"   After : {after_count} emails")
    print(f"   → {before_count - after_count} emails permanently deleted!")
else:
    print("\nCancelled — no emails were deleted.")

imap.close()
imap.logout()
