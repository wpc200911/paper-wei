import os
import json

HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'processed_history.json')

def load_history():
    """Load processed links from history file"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        except Exception as e:
            print(f"    ⚠️ Warning: Could not load history: {e}")
            return set()
    return set()

def save_history(history_set):
    """Save processed links to history file"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(list(history_set), f, indent=2)
    except Exception as e:
        print(f"    ⚠️ Warning: Could not save history: {e}")
