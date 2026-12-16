def search(db, name):
    return db.execute(f"SELECT id FROM products WHERE name = '{name}'").fetchall()
