import sys
import argparse
import requests

API_URL = "http://127.0.0.1:5000/inventory"

def handle_request_error(e):
    print("Error: Could not connect to the inventory API server.")
    print("Please make sure the Flask application is running at http://127.0.0.1:5000")
    sys.exit(1)

def list_items():
    try:
        response = requests.get(API_URL)
        if response.status_code == 200:
            items = response.json()
            if not items:
                print("Inventory is empty.")
                return
            print(f"{'ID':<5} | {'Product Name':<30} | {'Brand':<15} | {'Price':<8} | {'Stock':<6}")
            print("-" * 75)
            for item in items:
                name = item.get("product_name", "N/A")[:30]
                brand = item.get("brands", "N/A")[:15]
                price = f"${item.get('price', 0.0):.2f}"
                stock = item.get("stock", 0)
                print(f"{item.get('id'):<5} | {name:<30} | {brand:<15} | {price:<8} | {stock:<6}")
        else:
            print(f"Failed to fetch inventory. Server returned code {response.status_code}")
    except requests.RequestException as e:
        handle_request_error(e)

def view_item(item_id):
    try:
        response = requests.get(f"{API_URL}/{item_id}")
        if response.status_code == 200:
            item = response.json()
            print("--- Product Details ---")
            print(f"ID:           {item.get('id')}")
            print(f"Name:         {item.get('product_name')}")
            print(f"Brand:        {item.get('brands') or 'N/A'}")
            print(f"Price:        ${item.get('price'):.2f}")
            print(f"Stock:        {item.get('stock')}")
            print(f"Barcode:      {item.get('barcode') or 'N/A'}")
            print(f"Ingredients:  {item.get('ingredients_text') or 'N/A'}")
        elif response.status_code == 404:
            print(f"Item with ID {item_id} not found.")
        else:
            print(f"Failed to fetch item. Server returned code {response.status_code}")
    except requests.RequestException as e:
        handle_request_error(e)

def add_item(name, price, stock, barcode):
    # Interactive mode fallback
    if not name and not barcode:
        barcode = input("Enter Barcode (optional, press Enter to skip): ").strip()
        if not barcode:
            name = input("Enter Product Name: ").strip()
            if not name:
                print("Error: You must provide either a product name or a barcode to look up.")
                return

    if price is None:
        while True:
            try:
                price_input = input("Enter Price (e.g. 3.99): ").strip()
                price = float(price_input)
                break
            except ValueError:
                print("Invalid input. Price must be a decimal number.")

    if stock is None:
        while True:
            try:
                stock_input = input("Enter Stock Quantity (e.g. 50): ").strip()
                stock = int(stock_input)
                break
            except ValueError:
                print("Invalid input. Stock must be an integer.")

    payload = {
        "price": price,
        "stock": stock
    }
    if name:
        payload["product_name"] = name
    if barcode:
        payload["barcode"] = barcode

    try:
        response = requests.post(API_URL, json=payload)
        if response.status_code == 201:
            item = response.json()
            print(f"Success! Item added with ID {item.get('id')}.")
            print(f"Product Name: {item.get('product_name')}")
            print(f"Brand:        {item.get('brands') or 'N/A'}")
            print(f"Price:        ${item.get('price'):.2f}")
            print(f"Stock:        {item.get('stock')}")
        else:
            err = response.json().get("error", "Unknown error")
            print(f"Failed to add item: {err}")
    except requests.RequestException as e:
        handle_request_error(e)

def update_item(item_id, price, stock):
    # Interactive mode fallback if neither is supplied
    if price is None and stock is None:
        print("Choose fields to update:")
        price_input = input("Enter new Price (press Enter to skip): ").strip()
        if price_input:
            try:
                price = float(price_input)
            except ValueError:
                print("Invalid price format. Skipping price update.")
        
        stock_input = input("Enter new Stock (press Enter to skip): ").strip()
        if stock_input:
            try:
                stock = int(stock_input)
            except ValueError:
                print("Invalid stock format. Skipping stock update.")

    payload = {}
    if price is not None:
        payload["price"] = price
    if stock is not None:
        payload["stock"] = stock

    if not payload:
        print("No changes specified.")
        return

    try:
        response = requests.patch(f"{API_URL}/{item_id}", json=payload)
        if response.status_code == 200:
            item = response.json()
            print(f"Success! Item {item_id} has been updated.")
            print(f"Price: ${item.get('price'):.2f}")
            print(f"Stock: {item.get('stock')}")
        elif response.status_code == 404:
            print(f"Item with ID {item_id} not found.")
        else:
            err = response.json().get("error", "Unknown error")
            print(f"Failed to update item: {err}")
    except requests.RequestException as e:
        handle_request_error(e)

def delete_item(item_id):
    try:
        response = requests.delete(f"{API_URL}/{item_id}")
        if response.status_code == 200:
            print(f"Success: {response.json().get('message')}")
        elif response.status_code == 404:
            print(f"Item with ID {item_id} not found.")
        else:
            print(f"Failed to delete item. Server returned code {response.status_code}")
    except requests.RequestException as e:
        handle_request_error(e)

def find_on_api(barcode):
    """Query OpenFoodFacts API directly to verify product details."""
    url = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
    headers = {"User-Agent": "InventoryManagerApp/1.0 (Flask Inventory Demo)"}
    print(f"Searching OpenFoodFacts API for barcode: {barcode}...")
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == 1 and "product" in data:
                prod = data["product"]
                print("--- External Product Found ---")
                print(f"Product Name: {prod.get('product_name', 'N/A')}")
                print(f"Brand:        {prod.get('brands', 'N/A')}")
                print(f"Ingredients:  {prod.get('ingredients_text', 'N/A')[:100]}...")
                return
            else:
                print("Product not found in OpenFoodFacts API database.")
        else:
            print(f"Failed to connect. HTTP Status Code: {response.status_code}")
    except requests.RequestException as e:
        print(f"Network error querying external API: {e}")
    
    # Fallback simulation database check locally (since we can't run offline requests in some test settings)
    from app import MOCK_OFF_DATABASE
    if barcode in MOCK_OFF_DATABASE:
        prod = MOCK_OFF_DATABASE[barcode]
        print("\n--- Fallback Mock Product Found (Offline/Simulation) ---")
        print(f"Product Name: {prod.get('product_name')}")
        print(f"Brand:        {prod.get('brands')}")
        print(f"Ingredients:  {prod.get('ingredients_text')[:100]}...")
    else:
        print("Product not found in fallback mock database either.")

def main():
    parser = argparse.ArgumentParser(description="Inventory Management System CLI Client")
    subparsers = parser.add_subparsers(dest="command", help="Sub-command to run")

    # list
    subparsers.add_parser("list", help="List all inventory items")

    # view
    view_parser = subparsers.add_parser("view", help="View item details")
    view_parser.add_argument("id", type=int, help="Inventory Item ID")

    # add
    add_parser = subparsers.add_parser("add", help="Add new item")
    add_parser.add_argument("--name", help="Product Name")
    add_parser.add_argument("--price", type=float, help="Product Price")
    add_parser.add_argument("--stock", type=int, help="Stock Count")
    add_parser.add_argument("--barcode", help="Product Barcode")

    # update
    update_parser = subparsers.add_parser("update", help="Update item price and stock")
    update_parser.add_argument("id", type=int, help="Inventory Item ID")
    update_parser.add_argument("--price", type=float, help="New Price")
    update_parser.add_argument("--stock", type=int, help="New Stock count")

    # delete
    delete_parser = subparsers.add_parser("delete", help="Delete item from inventory")
    delete_parser.add_argument("id", type=int, help="Inventory Item ID")

    # find-api
    find_parser = subparsers.add_parser("find-api", help="Find item on OpenFoodFacts API")
    find_parser.add_argument("barcode", help="Product Barcode")

    args = parser.parse_args()

    if args.command == "list":
        list_items()
    elif args.command == "view":
        view_item(args.id)
    elif args.command == "add":
        add_item(args.name, args.price, args.stock, args.barcode)
    elif args.command == "update":
        update_item(args.id, args.price, args.stock)
    elif args.command == "delete":
        delete_item(args.id)
    elif args.command == "find-api":
        find_on_api(args.barcode)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
