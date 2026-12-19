
import sqlite3

def create_database():
    conn = sqlite3.connect("sales.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER PRIMARY KEY,
        name TEXT,
        city TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        product TEXT,
        amount REAL,
        order_date TEXT
    )
    """)

    customers = [
        (1, "Aarav", "Mumbai"),
        (2, "Priya", "Delhi"),
        (3, "Rahul", "Bangalore"),
        (4, "Neha", "Mumbai"),
        (5, "Riya", "Pune")
    ]

    orders = [
        (1, 1, "Laptop", 60000, "2026-12-01"),
        (2, 2, "Phone", 25000, "2026-12-02"),
        (3, 3, "Laptop", 65000, "2026-12-03"),
        (4, 4, "Headphones", 5000, "2026-12-04"),
        (5, 5, "Phone", 30000, "2026-12-05"),
        (6, 1, "Keyboard", 3000, "2026-12-06"),
        (7, 3, "Mouse", 2000, "2026-12-07")
    ]

    cursor.executemany(
        "INSERT OR REPLACE INTO customers VALUES (?, ?, ?)",
        customers
    )

    cursor.executemany(
        "INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)",
        orders
    )

    conn.commit()
    conn.close()

    print("Database created successfully!")

if __name__ == "__main__":
    create_database()

def execute_sql(query):
    import sqlite3

    # Open database in read-only mode
    conn = sqlite3.connect("file:sales.db?mode=ro", uri=True)

    # Block all database modifications
    def read_only_authorizer(action, arg1, arg2, database, trigger):
        blocked_actions = [
            sqlite3.SQLITE_INSERT,
            sqlite3.SQLITE_UPDATE,
            sqlite3.SQLITE_DELETE,
            sqlite3.SQLITE_CREATE_TABLE,
            sqlite3.SQLITE_DROP_TABLE,
            sqlite3.SQLITE_ALTER_TABLE,
            sqlite3.SQLITE_ATTACH,
            sqlite3.SQLITE_DETACH
        ]

        if action in blocked_actions:
            return sqlite3.SQLITE_DENY

        return sqlite3.SQLITE_OK

    conn.set_authorizer(read_only_authorizer)

    try:
        query = query.strip()

        if not query.upper().startswith(("SELECT", "WITH")):
            return "Error: Only SELECT queries are allowed."

        cursor = conn.execute(query)
        results = cursor.fetchall()

        return results

    except sqlite3.Error as e:
        return f"SQL Error: {e}"

    finally:
        conn.close()
