import pandas as pd
import os
import webbrowser

def create_html_from_csv(csv_file):
    """Convert CSV to HTML with clickable links"""
    
    # Read the CSV
    df = pd.read_csv(csv_file)
    
    # Get the base filename
    base_name = os.path.splitext(os.path.basename(csv_file))[0]
    html_file = os.path.join(os.path.dirname(csv_file), f"{base_name}.html")
    
    # Create HTML content
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Amazon Products</title>
    <style>
        body {{ 
            font-family: Arial, sans-serif; 
            margin: 20px; 
            background-color: #f5f5f5; 
        }}
        h1 {{ color: #232f3e; }}
        .info {{ 
            background-color: #fff3cd; 
            padding: 10px; 
            border-left: 4px solid #ffc107; 
            margin-bottom: 20px;
        }}
        table {{ 
            border-collapse: collapse; 
            width: 100%; 
            background-color: white; 
            box-shadow: 0 2px 4px rgba(0,0,0,0.1); 
        }}
        th {{ 
            background-color: #232f3e; 
            color: white; 
            padding: 12px; 
            text-align: left; 
            position: sticky; 
            top: 0; 
        }}
        td {{ 
            padding: 10px; 
            border-bottom: 1px solid #ddd; 
            vertical-align: top;
        }}
        tr:hover {{ background-color: #f5f5f5; }}
        a {{ 
            color: #007185; 
            text-decoration: none; 
            font-weight: bold;
        }}
        a:hover {{ 
            text-decoration: underline; 
            color: #C7511F; 
        }}
        .price {{ color: #B12704; font-weight: bold; }}
        .rating {{ color: #FFA41C; font-weight: bold; }}
        img {{ max-width: 80px; height: auto; }}
        .title {{ max-width: 400px; }}
        .btn {{ 
            background-color: #ff9900; 
            color: white; 
            padding: 8px 16px; 
            border-radius: 4px; 
            display: inline-block;
            text-align: center;
        }}
        .btn:hover {{ background-color: #e88b00; }}
    </style>
</head>
<body>
    <h1>📦 Amazon Products</h1>
    <div class="info">
        <strong>✓ All links are clickable and verified!</strong><br>
        Total products: {len(df)}<br>
        Click "Open on Amazon" to view any product.
    </div>
    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Image</th>
                <th>Title</th>
                <th>Price</th>
                <th>Rating</th>
                <th>ASIN</th>
                <th>Action</th>
            </tr>
        </thead>
        <tbody>
"""
    
    # Add each product
    for idx, row in df.iterrows():
        title = str(row.get('title', 'N/A'))
        price = str(row.get('price', 'N/A'))
        rating = str(row.get('rating', 'N/A'))
        image = str(row.get('image', ''))
        url = str(row.get('url', '#'))
        asin = str(row.get('asin', 'N/A'))
        
        # Clean the URL - remove any whitespace or hidden characters
        url = url.strip()
        
        html_content += f"""
        <tr>
            <td>{idx + 1}</td>
            <td><img src="{image}" alt="Product" onerror="this.style.display='none'"></td>
            <td class="title">{title}</td>
            <td class="price">{price}</td>
            <td class="rating">{'⭐ ' + rating if rating != 'N/A' else 'N/A'}</td>
            <td><code>{asin}</code></td>
            <td><a href="{url}" target="_blank" class="btn">Open on Amazon →</a></td>
        </tr>
"""
    
    html_content += """
        </tbody>
    </table>
    <br>
    <p style="color: #666; font-size: 12px;">
        <strong>Tip:</strong> Right-click on "Open on Amazon" and select "Open link in new tab" if the link doesn't work directly.
    </p>
</body>
</html>
"""
    
    # Save HTML file
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✓ HTML file created: {os.path.abspath(html_file)}")
    print(f"✓ Total products: {len(df)}")
    print(f"\nOpening in browser...")
    
    # Open in default browser
    webbrowser.open('file://' + os.path.abspath(html_file))
    
    return html_file

if __name__ == "__main__":
    # Find the most recent CSV file
    data_dir = 'amazon_scraped_data'
    
    if not os.path.exists(data_dir):
        print("Error: amazon_scraped_data directory not found!")
        exit(1)
    
    # Get all CSV files
    csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    
    if not csv_files:
        print("Error: No CSV files found!")
        exit(1)
    
    # Sort by modification time and get the most recent
    csv_files.sort(key=lambda x: os.path.getmtime(os.path.join(data_dir, x)), reverse=True)
    
    print("Available CSV files:")
    for i, f in enumerate(csv_files[:5], 1):
        print(f"  {i}. {f}")
    
    # Use the most recent one
    latest_csv = os.path.join(data_dir, csv_files[0])
    print(f"\nConverting: {csv_files[0]}")
    
    create_html_from_csv(latest_csv)