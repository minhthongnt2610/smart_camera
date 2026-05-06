import sqlite3
conn = sqlite3.connect('face_embeddings.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = c.fetchall()
print("Tables:", tables)
for t in tables:
    c.execute(f"SELECT * FROM {t[0]} LIMIT 5")
    cols = [desc[0] for desc in c.description]
    print(f"\n--- {t[0]} ---")
    print("Columns:", cols)
    for row in c.fetchall():
        print(row)
conn.close()
