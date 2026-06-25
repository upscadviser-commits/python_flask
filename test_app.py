import pytest
import requests
from unittest.mock import patch, MagicMock
from app import app, inventory, next_id
import app as app_module
import cli

@pytest.fixture
def client():
    app.config['TESTING'] = True
    # Reset inventory to a standard state for each test
    app_module.inventory = [
        {
            "id": 1,
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "ingredients_text": "Filtered water, almonds, cane sugar, sea salt, locust bean gum, gellan gum, natural flavor.",
            "price": 3.99,
            "stock": 50,
            "barcode": "025293000984"
        },
        {
            "id": 2,
            "product_name": "Organic Brown Rice Pasta",
            "brands": "Jovial",
            "ingredients_text": "Organic brown rice flour, water.",
            "price": 4.49,
            "stock": 30,
            "barcode": "737628011862"
        }
    ]
    app_module.next_id = 3
    with app.test_client() as client:
        yield client

# -----------------
# API Route Tests
# -----------------

def test_get_inventory(client):
    rv = client.get('/inventory')
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data) == 2
    assert data[0]['product_name'] == "Organic Almond Milk"

def test_get_item_success(client):
    rv = client.get('/inventory/1')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['product_name'] == "Organic Almond Milk"
    assert data['price'] == 3.99

def test_get_item_not_found(client):
    rv = client.get('/inventory/999')
    assert rv.status_code == 404
    assert "error" in rv.get_json()

def test_add_item_success_no_barcode(client):
    payload = {
        "product_name": "Test Drink",
        "price": 1.99,
        "stock": 100,
        "brands": "TestBrand"
    }
    rv = client.post('/inventory', json=payload)
    assert rv.status_code == 201
    data = rv.get_json()
    assert data['id'] == 3
    assert data['product_name'] == "Test Drink"
    assert data['price'] == 1.99
    assert len(app_module.inventory) == 3

def test_add_item_missing_fields(client):
    payload = {
        "product_name": "Bad Drink"
    }
    rv = client.post('/inventory', json=payload)
    assert rv.status_code == 400
    assert "Price and stock are required fields" in rv.get_json()['error']

def test_add_item_invalid_types(client):
    payload = {
        "product_name": "Bad Drink",
        "price": "not-a-float",
        "stock": 10
    }
    rv = client.post('/inventory', json=payload)
    assert rv.status_code == 400
    assert "Invalid price or stock format" in rv.get_json()['error']

@patch('app.requests.get')
def test_add_item_with_real_barcode_external_api_success(mock_get, client):
    # Setup mock response from OpenFoodFacts
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": 1,
        "product": {
            "product_name": "Mock External Milk",
            "brands": "MockBrand",
            "ingredients_text": "Water, Oats, Sugar."
        }
    }
    mock_get.return_value = mock_response

    payload = {
        "barcode": "1111111111",
        "price": 2.50,
        "stock": 20
    }
    rv = client.post('/inventory', json=payload)
    assert rv.status_code == 201
    data = rv.get_json()
    assert data['product_name'] == "Mock External Milk"
    assert data['brands'] == "MockBrand"
    assert data['ingredients_text'] == "Water, Oats, Sugar."

@patch('app.requests.get')
def test_add_item_with_barcode_external_api_fallback_to_mock_db(mock_get, client):
    # Simulate external API HTTP error or timeout
    mock_get.side_effect = requests.RequestException("Connection Timeout")

    # Use barcode from MOCK_OFF_DATABASE
    payload = {
        "barcode": "012000000133",  # Pepsi Cola in mock database
        "price": 1.50,
        "stock": 40
    }
    rv = client.post('/inventory', json=payload)
    assert rv.status_code == 201
    data = rv.get_json()
    assert data['product_name'] == "Pepsi Cola"
    assert data['brands'] == "Pepsi"

def test_update_item_success(client):
    payload = {
        "price": 4.99,
        "stock": 60,
        "description": "Updated Description"
    }
    rv = client.patch('/inventory/1', json=payload)
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['price'] == 4.99
    assert data['stock'] == 60
    assert data['description'] == "Updated Description"

def test_update_item_not_found(client):
    rv = client.patch('/inventory/999', json={"price": 1.0})
    assert rv.status_code == 404

def test_delete_item_success(client):
    rv = client.delete('/inventory/1')
    assert rv.status_code == 200
    assert "deleted successfully" in rv.get_json()['message']
    assert len(app_module.inventory) == 1

# -----------------
# CLI Method Tests
# -----------------

@patch('cli.requests.get')
@patch('builtins.print')
def test_cli_list_items(mock_print, mock_requests_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {
            "id": 1,
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "price": 3.99,
            "stock": 50
        }
    ]
    mock_requests_get.return_value = mock_response

    cli.list_items()
    mock_print.assert_any_call("1     | Organic Almond Milk            | Silk            | $3.99    | 50    ")

@patch('cli.requests.get')
@patch('builtins.print')
def test_cli_view_item(mock_print, mock_requests_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "price": 3.99,
        "stock": 50,
        "barcode": "025293000984",
        "ingredients_text": "Filtered water..."
    }
    mock_requests_get.return_value = mock_response

    cli.view_item(1)
    mock_print.assert_any_call("Name:         Organic Almond Milk")
    mock_print.assert_any_call("Brand:        Silk")

@patch('cli.requests.post')
@patch('builtins.print')
def test_cli_add_item(mock_print, mock_requests_post):
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.json.return_value = {
        "id": 3,
        "product_name": "New Item",
        "brands": "NewBrand",
        "price": 5.99,
        "stock": 10
    }
    mock_requests_post.return_value = mock_response

    cli.add_item("New Item", 5.99, 10, None)
    mock_print.assert_any_call("Success! Item added with ID 3.")

@patch('cli.requests.patch')
@patch('builtins.print')
def test_cli_update_item(mock_print, mock_requests_patch):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": 1,
        "price": 4.50,
        "stock": 55
    }
    mock_requests_patch.return_value = mock_response

    cli.update_item(1, 4.50, 55)
    mock_print.assert_any_call("Success! Item 1 has been updated.")

@patch('cli.requests.delete')
@patch('builtins.print')
def test_cli_delete_item(mock_print, mock_requests_delete):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"message": "Item 1 deleted successfully"}
    mock_requests_delete.return_value = mock_response

    cli.delete_item(1)
    mock_print.assert_any_call("Success: Item 1 deleted successfully")

@patch('cli.requests.get')
@patch('builtins.print')
def test_cli_find_on_api_success(mock_print, mock_requests_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": 1,
        "product": {
            "product_name": "API Soda",
            "brands": "APIBrand",
            "ingredients_text": "Soda water, caramel."
        }
    }
    mock_requests_get.return_value = mock_response

    cli.find_on_api("12345")
    mock_print.assert_any_call("Product Name: API Soda")
    mock_print.assert_any_call("Brand:        APIBrand")
