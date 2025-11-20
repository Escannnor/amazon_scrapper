import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, quote_plus
import pandas as pd
import time
import random
import os
import sqlite3
from datetime import datetime
import re

# Configuration
BASE_URL = 'https://www.amazon.com'
SEARCH_URL = f"{BASE_URL}/s?k="

def get_random_delay():
    """Return a random delay between 1 to 3 seconds to avoid blocking"""
    return random.uniform(1, 3)

def get_amazon_headers():
    return {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Referer': 'https://www.amazon.com/'
    }

def print_product_info(product):
    """Print product information in a readable format"""
    print("\n" + "="*80)
    print(f"Title: {product.get('title', 'N/A')}")
    print(f"Price: {product.get('price', 'N/A')}")
    print(f"Rating: {product.get('rating', 'N/A')}")
    print(f"Description: {product.get('description', 'N/A')}")
    print(f"URL: {product.get('url', 'N/A')}")
    print("="*80)

def create_database(db_path):
    """Create database and tables if they don't exist"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create products table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            price TEXT,
            rating TEXT,
            image_url TEXT,
            product_url TEXT,
            asin TEXT,
            description TEXT,
            search_term TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Try to add ASIN column if table already exists without it
        try:
            cursor.execute('ALTER TABLE products ADD COLUMN asin TEXT')
            conn.commit()
        except:
            pass  # Column already exists
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error creating database: {str(e)}")
        return False

def save_to_database(products, search_term, db_path):
    """Save products to SQLite database"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        for product in products:
            cursor.execute('''
            INSERT INTO products (title, price, rating, image_url, product_url, asin, description, search_term)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product.get('title', 'N/A'),
                product.get('price', 'N/A'),
                product.get('rating', 'N/A'),
                product.get('image', 'N/A'),
                product.get('url', 'N/A'),
                product.get('asin', 'N/A'),
                product.get('description', 'N/A'),
                search_term
            ))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving to database: {str(e)}")
        print(f"Product data keys: {list(products[0].keys()) if products else 'No products'}")
        return False

def get_database_stats(db_path):
    """Get statistics from the database"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM products")
        total_products = cursor.fetchone()[0]
        
        cursor.execute("SELECT DISTINCT search_term FROM products")
        search_terms = cursor.fetchall()
        
        cursor.execute("SELECT MAX(scraped_at) FROM products")
        last_scraped = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_products': total_products,
            'search_terms': [term[0] for term in search_terms],
            'last_scraped': last_scraped
        }
    except Exception as e:
        print(f"Error getting database stats: {str(e)}")
        return None

def get_product_info(url):
    try:
        time.sleep(get_random_delay())
        response = requests.get(url, headers=get_amazon_headers(), timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Extract product information
        title_elem = soup.select_one('span#productTitle')
        title = title_elem.get_text(strip=True) if title_elem else 'N/A'
        
        price_elem = soup.select_one('span.a-price .a-offscreen')
        price = price_elem.get_text(strip=True) if price_elem else 'N/A'
        
        rating_elem = soup.select_one('span.a-icon-alt')
        rating = rating_elem.get_text(strip=True).split(' ')[0] if rating_elem else 'N/A'
        
        image_elem = soup.select_one('#landingImage, #imgBlkFront')
        image = image_elem.get('data-old-hires', image_elem.get('src', 'N/A')) if image_elem else 'N/A'
        
        description_elem = soup.select_one('#productDescription, #feature-bullets')
        description = description_elem.get_text(' ', strip=True) if description_elem else 'N/A'
        
        product_info = {
            'title': title,
            'price': price,
            'rating': rating,
            'image': image,
            'description': description[:200] + '...' if description != 'N/A' and len(description) > 200 else description,
            'url': url
        }
        
        # Print the product info to terminal
        print_product_info(product_info)
        return product_info
        
    except Exception as e:
        print(f"\nError scraping {url}: {str(e)}")
        return None

def parse_search_page(search_term, page=1):
    try:
        # Format search URL
        search_query = quote_plus(search_term)
        url = f"{SEARCH_URL}{search_query}&page={page}"
        
        print(f"\nScraping page {page}: {url}")
        time.sleep(get_random_delay())
        
        response = requests.get(url, headers=get_amazon_headers(), timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        products = soup.select('div[data-component-type="s-search-result"]')
        
        print(f"Found {len(products)} products on page {page}")
        return products
        
    except Exception as e:
        print(f"Error parsing search page: {str(e)}")
        return []

def extract_search_page_data(product_elem):
    """Extract product data directly from search results page with improved URL handling"""
    try:
        # Get ASIN from data attribute (most reliable method)
        asin = product_elem.get('data-asin', '').strip()
        
        # Title
        title_elem = product_elem.select_one('h2 a span')
        if not title_elem:
            title_elem = product_elem.select_one('h2 span')
        title = title_elem.get_text(strip=True) if title_elem else 'N/A'
        
        # Price - try multiple selectors
        price_elem = product_elem.select_one('span.a-price span.a-offscreen')
        if not price_elem:
            price_elem = product_elem.select_one('span.a-price-whole')
        price = price_elem.get_text(strip=True) if price_elem else 'N/A'
        
        # Rating
        rating_elem = product_elem.select_one('span.a-icon-alt')
        rating_text = rating_elem.get_text(strip=True) if rating_elem else 'N/A'
        if rating_text != 'N/A' and 'out of' in rating_text:
            rating = rating_text.split(' ')[0]
        else:
            rating = rating_text
        
        # URL - Build from ASIN (most reliable) or extract from link
        url = 'N/A'
        if asin:
            # Build clean URL directly from ASIN
            url = f"{BASE_URL}/dp/{asin}"
        else:
            # Fallback: extract from link element
            link_elem = product_elem.select_one('h2 a')
            if link_elem and link_elem.get('href'):
                href = link_elem.get('href')
                
                # Check if it's a sponsored link (sspa/click)
                if '/sspa/click' in href or 'sspa' in href:
                    # Try to extract ASIN from sponsored link
                    asin_match = re.search(r'/dp/([A-Z0-9]{10})', href)
                    if asin_match:
                        url = f"{BASE_URL}/dp/{asin_match.group(1)}"
                    else:
                        # Mark as sponsored if we can't extract ASIN
                        url = 'N/A'
                else:
                    # Regular product link - extract clean URL
                    full_url = urljoin(BASE_URL, href)
                    # Try to extract just the /dp/ASIN part
                    asin_match = re.search(r'/dp/([A-Z0-9]{10})', full_url)
                    if asin_match:
                        url = f"{BASE_URL}/dp/{asin_match.group(1)}"
                    else:
                        # Fallback to full URL without query params
                        url = full_url.split('?')[0] if '?' in full_url else full_url
        
        # Image
        img_elem = product_elem.select_one('img.s-image')
        if not img_elem:
            img_elem = product_elem.select_one('img')
        image = img_elem.get('src') if img_elem else 'N/A'
        
        return {
            'title': title,
            'price': price,
            'rating': rating,
            'image': image,
            'url': url,
            'description': 'Extracted from search page',
            'asin': asin if asin else 'N/A'
        }
        
    except Exception as e:
        print(f"    Error extracting product data: {str(e)}")
        return None

def scrape_amazon_products(search_term, num_pages=1):
    all_products = []
    
    for page in range(1, num_pages + 1):
        products = parse_search_page(search_term, page)
        if not products:
            break
            
        print(f"\nProcessing {len(products)} products from page {page}...")
        
        for i, product in enumerate(products, 1):
            try:
                # Try to extract data directly from search results first
                product_info = extract_search_page_data(product)
                if product_info and product_info['title'] != 'N/A':
                    all_products.append(product_info)
                    print(f"  [{i:2d}] ✓ {product_info['title'][:50]}...")
                    print(f"       Price: {product_info['price']} | Rating: {product_info['rating']}")
                    if product_info['url'] != 'N/A':
                        print(f"       URL: {product_info['url']}")
                    print()
                else:
                    print(f"  [{i:2d}] ✗ Could not extract product data")
                
            except Exception as e:
                print(f"  [{i:2d}] ✗ Error processing product: {str(e)}")
                continue
                
    return all_products

def main():
    print("=== Amazon Product Scraper with Database ===\n")
    
    # Create a directory for outputs if it doesn't exist
    output_dir = 'amazon_scraped_data'
    os.makedirs(output_dir, exist_ok=True)
    
    # Setup database
    db_path = os.path.join(output_dir, 'amazon_products.db')
    if create_database(db_path):
        print(f"Database ready: {os.path.abspath(db_path)}")
        
        # Show database stats if it exists
        stats = get_database_stats(db_path)
        if stats and stats['total_products'] > 0:
            print(f"Database contains {stats['total_products']} products from {len(stats['search_terms'])} different searches")
            print(f"Last scraped: {stats['last_scraped']}")
    else:
        print("Warning: Could not setup database. Will save to CSV only.")
    
    # Get user input
    search_term = input("Enter product to search for: ").strip()
    if not search_term:
        print("No search term provided. Using 'headphones' as default.")
        search_term = "headphones"
    
    try:
        num_pages = int(input("How many pages to scrape? (1-10): ").strip() or "1")
        num_pages = max(1, min(10, num_pages))
    except ValueError:
        print("Invalid input. Defaulting to 1 page.")
        num_pages = 1
    
    print(f"\n{'='*80}")
    print(f"Starting to scrape {num_pages} page(s) for '{search_term}'...")
    print(f"Output will be saved in: {os.path.abspath(output_dir)}")
    print("="*80 + "\n")
    
    # Scrape products
    products = scrape_amazon_products(search_term, num_pages)
    
    # Save results
    timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
    filename = f'amazon_{search_term.replace(" ", "_")}_{timestamp}.csv'
    filepath = os.path.join(output_dir, filename)
    
    if products:
        try:
            df = pd.DataFrame(products)
            
            # Save to CSV with proper encoding
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            
            # Save to database
            db_saved = save_to_database(products, search_term, db_path)
            
            print("\n" + "="*80)
            print(f"Successfully scraped {len(products)} products!")
            print(f"CSV file saved to: {os.path.abspath(filepath)}")
            print(f"File size: {os.path.getsize(filepath)} bytes")
            if db_saved:
                print(f"Database updated: {os.path.abspath(db_path)}")
                # Show updated database stats
                stats = get_database_stats(db_path)
                if stats:
                    print(f"Total products in database: {stats['total_products']}")
            else:
                print("Warning: Could not save to database")
            print("="*80)
            
            # Show first few rows in terminal
            print("\nFirst few rows of scraped data:")
            print("-"*40)
            print(df.head().to_string())
            print("\nTo view the full data, open the CSV file in Excel or any spreadsheet software.")
            
        except Exception as e:
            print(f"\nError saving CSV file: {str(e)}")
            # Create a simple fallback CSV
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("title,price,rating,image,url,description\n")
                for product in products:
                    f.write(f"\"{product.get('title', 'N/A')}\",\"{product.get('price', 'N/A')}\",\"{product.get('rating', 'N/A')}\",\"{product.get('image', 'N/A')}\",\"{product.get('url', 'N/A')}\",\"{product.get('description', 'N/A')}\"\n")
            print(f"\nFallback CSV created: {os.path.abspath(filepath)}")
    else:
        print("\nNo products were scraped. Creating empty CSV file for debugging...")
        # Create empty CSV with headers for debugging
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("title,price,rating,image,url,description\n")
            f.write("\"No products found\",\"N/A\",\"N/A\",\"N/A\",\"N/A\",\"The scraper did not find any products. Amazon may have blocked the request or changed their page structure.\"\n")
        print(f"Empty CSV file created at: {os.path.abspath(filepath)}")
        print("This indicates that no products were successfully extracted from the search pages.")

if __name__ == '__main__':
    main()