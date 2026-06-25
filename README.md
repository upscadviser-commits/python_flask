# Inventory Management System

A lightweight Python and Flask-based inventory management system designed for small retail stores. It features a Flask REST API, integration with the OpenFoodFacts API, a CLI interface, and automated tests.

## Features
- **Flask REST API**: CRUD operations (`GET`, `POST`, `PATCH`, `DELETE`) for inventory items.
- **OpenFoodFacts Integration**: Automatically fetch and enrich product details (brands, ingredients, name) using barcode lookups.
- **Interactive CLI Client**: Manage inventory directly from your terminal.
- **Robust Mock Suite**: Fallback mock database for offline usage or unrecognized barcodes.
- **Unit Tests**: Full coverage of API endpoints, external requests, and CLI tools using `pytest` and `unittest.mock`.

---

## Installation & Setup

1. **Navigate to the Project Directory**:
   ```bash
   cd python_flask
   ```

2. **Set Up a Virtual Environment & Activate**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## Running the Application

### 1. Start the Flask Backend Server
To run the API server locally:
```bash
python app.py
```
By default, the server runs on [http://127.0.0.1:5000](http://127.0.0.1:5000). Keep this running in one terminal window.

### 2. Run CLI Commands
In a separate terminal window (with the virtual environment activated), use `cli.py` to interact with the inventory API.

#### List All Items:
```bash
python cli.py list
```

#### View Item Details:
```bash
python cli.py view 1
```

#### Add a New Item:
- **Interactive Prompts**:
  ```bash
  python cli.py add
  ```
- **CLI Arguments**:
  ```bash
  python cli.py add --name "Soda Can" --price 1.25 --stock 100
  ```
- **With a Barcode (Enrichment from OpenFoodFacts)**:
  ```bash
  python cli.py add --barcode "737628011862" --price 4.49 --stock 30
  ```

#### Update Item Price and/or Stock:
```bash
python cli.py update 1 --price 4.25 --stock 45
```

#### Delete an Item:
```bash
python cli.py delete 1
```

#### Search OpenFoodFacts Directly:
```bash
python cli.py find-api 025293000984
```

---

## API Endpoints Reference

| Method | Endpoint | Description | Sample JSON Request Body |
| :--- | :--- | :--- | :--- |
| **GET** | `/inventory` | Fetch all inventory items. | *None* |
| **GET** | `/inventory/<id>` | Fetch a single item by ID. | *None* |
| **POST** | `/inventory` | Add a new inventory item. | `{"product_name": "Milk", "price": 2.99, "stock": 20, "barcode": "..."}` |
| **PATCH** | `/inventory/<id>` | Update item details. | `{"price": 3.49, "stock": 18}` |
| **DELETE** | `/inventory/<id>` | Remove item from inventory. | *None* |

---

## Running Tests

To execute unit tests:
```bash
pytest test_app.py
```
