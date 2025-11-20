import sqlite3
import pandas as pd
import os

def check_database():
    db_path = os.path.join('amazon_scraped_data', 'amazon_products.db')
    
    if not os.path.exists(db_path):
        print("Database not found!")
        return
    
    conn = sqlite3.connect(db_path)
    
    print("=== Database Statistics ===")
    cursor = conn.cursor()
    
    # Total products
    cursor.execute("SELECT COUNT(*) FROM products")
    total = cursor.fetchone()[0]
    print(f"Total products: {total}")
    
    # Search terms
    cursor.execute("SELECT search_term, COUNT(*) FROM products GROUP BY search_term")
    search_stats = cursor.fetchall()
    print("\nProducts per search term:")
    for term, count in search_stats:
        print(f"  {term}: {count} products")
    
    # Recent entries
    cursor.execute("SELECT title, price, rating, product_url, scraped_at FROM products ORDER BY id DESC LIMIT 5")
    recent = cursor.fetchall()
    print("\nRecent entries:")
    for i, (title, price, rating, url, scraped_at) in enumerate(recent, 1):
        print(f"  {i}. {title[:50]}...")
        print(f"     Price: {price} | Rating: {rating}")
        print(f"     URL: {url}")
        print(f"     Scraped: {scraped_at}")
        print()
    
    # Export recent to CSV for inspection
    df = pd.read_sql_query("SELECT * FROM products ORDER BY id DESC LIMIT 10", conn)
    df.to_csv('recent_products.csv', index=False)
    print(f"Exported 10 most recent products to: {os.path.abspath('recent_products.csv')}")
    
    conn.close()

if __name__ == "__main__":
    check_database()