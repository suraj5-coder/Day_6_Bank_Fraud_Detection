import sqlite3
import json
import os

# Files
DB_FILE = "fraud_db.sqlite"
JSON_FILE = "fraud_db.json"

def sync_json_to_sqlite():
    if not os.path.exists(JSON_FILE):
        print(f"❌ Error: {JSON_FILE} not found.")
        return

    # 1. Read the JSON data
    with open(JSON_FILE, 'r') as f:
        data = json.load(f)
    
    # Get a list of all valid UserNames from the JSON file
    # We will use this to delete anyone NOT in this list
    valid_usernames = [entry['userName'] for entry in data]
    
    print(f"📖 Read {len(data)} cases from {JSON_FILE}")

    # 2. Connect to the SQLite Database
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # 3. Create table if it doesn't exist
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fraud_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            userName TEXT NOT NULL,
            securityIdentifier TEXT,
            cardEnding TEXT,
            transactionName TEXT,
            transactionAmount TEXT,
            transactionTime TEXT,
            transactionSource TEXT,
            case_status TEXT DEFAULT 'pending_review',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # --- NEW STEP: DELETE OLD RECORDS ---
    # Delete any user in the DB who is NOT in our new JSON list
    if valid_usernames:
        placeholders = ', '.join(['?'] * len(valid_usernames))
        query = f"DELETE FROM fraud_cases WHERE userName NOT IN ({placeholders})"
        cur.execute(query, valid_usernames)
    else:
        # If JSON is empty, clear the whole table
        cur.execute("DELETE FROM fraud_cases")
        
    deleted_count = cur.rowcount
    if deleted_count > 0:
        print(f"   🗑️ Removed {deleted_count} old records that were not in JSON.")

    # 4. Upsert (Update or Insert) the remaining records
    for case in data:
        cur.execute("SELECT id FROM fraud_cases WHERE userName = ?", (case['userName'],))
        row = cur.fetchone()

        if row:
            print(f"   🔄 Updating: {case['userName']}")
            cur.execute("""
                UPDATE fraud_cases SET 
                securityIdentifier=?, cardEnding=?, transactionName=?, 
                transactionAmount=?, transactionTime=?, transactionSource=?, 
                case_status=?, notes=?, updated_at=datetime('now')
                WHERE userName=?
            """, (
                case['securityIdentifier'], case['cardEnding'], case['transactionName'],
                case['transactionAmount'], case['transactionTime'], case['transactionSource'],
                case['case_status'], case['notes'], case['userName']
            ))
        else:
            print(f"   ➕ Inserting: {case['userName']}")
            cur.execute("""
                INSERT INTO fraud_cases (
                    userName, securityIdentifier, cardEnding, transactionName,
                    transactionAmount, transactionTime, transactionSource, 
                    case_status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                case['userName'], case['securityIdentifier'], case['cardEnding'], 
                case['transactionName'], case['transactionAmount'], case['transactionTime'], 
                case['transactionSource'], case['case_status'], case['notes']
            ))

    conn.commit()
    conn.close()
    print("✅ Sync complete! Database is now an exact copy of your JSON.")

if __name__ == "__main__":
    sync_json_to_sqlite()