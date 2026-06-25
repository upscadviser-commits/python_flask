import os
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

# Simulated Database - In-Memory Array
inventory = [
    {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": "Filtered water, almonds, cane sugar, sea salt, locust bean gum, gellan gum, natural flavor.",
        "price": 3.99,
        "stock": 50,
        "barcode": "025293000984",
        "description": "Smooth and creamy organic almond milk."
    },
    {
        "id": 2,
        "product_name": "Organic Brown Rice Pasta",
        "brands": "Jovial",
        "ingredients_text": "Organic brown rice flour, water.",
        "price": 4.49,
        "stock": 30,
        "barcode": "737628011862",
        "description": "Gluten-free brown rice pasta."
    },
    {
        "id": 3,
        "product_name": "Pepsi Cola",
        "brands": "Pepsi",
        "ingredients_text": "Carbonated water, high fructose corn syrup, caramel color, sugar, phosphoric acid, caffeine, citric acid, natural flavor.",
        "price": 1.99,
        "stock": 80,
        "barcode": "012000000133",
        "description": "Classic carbonated soft drink."
    }
]

# Next ID tracking
next_id = 4

# Local Mock Database for OpenFoodFacts API fallback / simulation
MOCK_OFF_DATABASE = {
    "025293000984": {
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": "Filtered water, almonds, cane sugar, sea salt, locust bean gum, gellan gum, natural flavor."
    },
    "737628011862": {
        "product_name": "Organic Brown Rice Pasta",
        "brands": "Jovial",
        "ingredients_text": "Organic brown rice flour, water."
    },
    "012000000133": {
        "product_name": "Pepsi Cola",
        "brands": "Pepsi",
        "ingredients_text": "Carbonated water, high fructose corn syrup, caramel color, sugar, phosphoric acid, caffeine, citric acid, natural flavor."
    }
}

def fetch_external_product(barcode):
    """
    Fetches product details from OpenFoodFacts API using a barcode.
    Falls back to a local mock database if not found or on network failure.
    """
    if not barcode:
        return None

    # Try calling the external API first
    url = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
    headers = {"User-Agent": "InventoryManagerApp/1.0 (Flask Inventory Demo)"}
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == 1 and "product" in data:
                prod = data["product"]
                return {
                    "product_name": prod.get("product_name", ""),
                    "brands": prod.get("brands", ""),
                    "ingredients_text": prod.get("ingredients_text", "")
                }
    except requests.RequestException:
        # Fallback silently to mock database in case of connection errors/timeout
        pass

    # Fallback to local mock database
    return MOCK_OFF_DATABASE.get(barcode)

@app.route('/inventory', methods=['GET'])
def get_inventory():
    """Fetch all inventory items."""
    return jsonify(inventory), 200

@app.route('/inventory/<int:item_id>', methods=['GET'])
def get_item(item_id):
    """Fetch a single inventory item by ID."""
    item = next((i for i in inventory if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item), 200

@app.route('/inventory', methods=['POST'])
def add_item():
    """
    Add a new inventory item.
    Enriches item details with OpenFoodFacts if barcode is provided.
    """
    global next_id
    data = request.get_json() or {}

    # Validation
    price = data.get("price")
    stock = data.get("stock")
    barcode = data.get("barcode")
    product_name = data.get("product_name")

    if price is None or stock is None:
        return jsonify({"error": "Price and stock are required fields"}), 400

    try:
        price = float(price)
        stock = int(stock)
    except ValueError:
        return jsonify({"error": "Invalid price or stock format"}), 400

    # Enrich from OpenFoodFacts if barcode is present
    enriched_data = None
    if barcode:
        enriched_data = fetch_external_product(str(barcode))

    # Construct product info
    final_name = product_name
    final_brands = data.get("brands", "")
    final_ingredients = data.get("ingredients_text", "")

    if enriched_data:
        # If API provided a name, use it or fallback to the provided one
        final_name = final_name or enriched_data.get("product_name")
        final_brands = final_brands or enriched_data.get("brands")
        final_ingredients = final_ingredients or enriched_data.get("ingredients_text")

    # If name is still missing, we can't create the item
    if not final_name:
        return jsonify({"error": "Product name is required (could not be fetched automatically)"}), 400

    new_item = {
        "id": next_id,
        "product_name": final_name,
        "brands": final_brands,
        "ingredients_text": final_ingredients,
        "price": price,
        "stock": stock,
        "barcode": barcode
    }
    inventory.append(new_item)
    next_id += 1

    return jsonify(new_item), 201

@app.route('/inventory/<int:item_id>', methods=['PATCH'])
def update_item(item_id):
    """Update details (price, stock, etc.) of an inventory item."""
    item = next((i for i in inventory if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    data = request.get_json() or {}

    # Update only fields if they are provided
    if "price" in data:
        try:
            item["price"] = float(data["price"])
        except ValueError:
            return jsonify({"error": "Invalid price format"}), 400

    if "stock" in data:
        try:
            item["stock"] = int(data["stock"])
        except ValueError:
            return jsonify({"error": "Invalid stock format"}), 400

    if "product_name" in data:
        item["product_name"] = str(data["product_name"])

    if "brands" in data:
        item["brands"] = str(data["brands"])

    if "ingredients_text" in data:
        item["ingredients_text"] = str(data["ingredients_text"])

    if "description" in data:
        item["description"] = str(data["description"])

    return jsonify(item), 200

@app.route('/inventory/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    """Remove an item from the inventory."""
    global inventory
    item = next((i for i in inventory if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "Item not found"}), 404

    inventory = [i for i in inventory if i["id"] != item_id]
    return jsonify({"message": f"Item {item_id} deleted successfully"}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)
