from datetime import datetime, timezone
from uuid import uuid4
import re
import pytest
import requests
from playwright.sync_api import Page, expect

# Import the Calculation model for direct model tests.
from app.models.calculation import Calculation

# ---------------------------------------------------------------------------
# Helper Fixtures and Functions
# ---------------------------------------------------------------------------
@pytest.fixture
def base_url(fastapi_server: str) -> str:
    """
    Returns the FastAPI server base URL without a trailing slash.
    """
    return fastapi_server.rstrip("/")

def _parse_datetime(dt_str: str) -> datetime:
    """Helper function to parse datetime strings from API responses."""
    if dt_str.endswith('Z'):
        dt_str = dt_str.replace('Z', '+00:00')
    return datetime.fromisoformat(dt_str)

def register_and_login(base_url: str, user_data: dict) -> dict:
    """
    Registers a new user and logs in, returning the token response data.
    """
    reg_url = f"{base_url}/auth/register"
    login_url = f"{base_url}/auth/login"
    
    reg_response = requests.post(reg_url, json=user_data)
    assert reg_response.status_code == 201, f"User registration failed: {reg_response.text}"
    
    login_payload = {
        "username": user_data["username"],
        "password": user_data["password"]
    }
    login_response = requests.post(login_url, json=login_payload)
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    return login_response.json()

# ---------------------------------------------------------------------------
# Health and Auth Endpoint Tests
# ---------------------------------------------------------------------------
def test_health_endpoint(base_url: str):
    url = f"{base_url}/health"
    response = requests.get(url)
    assert response.status_code == 200, f"Expected status code 200 but got {response.status_code}. Response: {response.text}"
    assert response.json() == {"status": "ok"}, "Unexpected response from /health."

def test_user_registration(base_url: str):
    url = f"{base_url}/auth/register"
    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "email": "alice.smith@example.com",
        "username": "alicesmith",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    response = requests.post(url, json=payload)
    assert response.status_code == 201, f"Expected 201 but got {response.status_code}. Response: {response.text}"
    data = response.json()
    for key in ["id", "username", "email", "first_name", "last_name", "is_active", "is_verified"]:
        assert key in data, f"Field '{key}' missing in registration response."
    assert data["username"] == "alicesmith"
    assert data["email"] == "alice.smith@example.com"
    assert data["first_name"] == "Alice"
    assert data["last_name"] == "Smith"
    assert data["is_active"] is True
    assert data["is_verified"] is False

def test_user_login(base_url: str):
    reg_url = f"{base_url}/auth/register"
    login_url = f"{base_url}/auth/login"
    
    test_user = {
        "first_name": "Bob",
        "last_name": "Jones",
        "email": "bob.jones@example.com",
        "username": "bobjones",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    
    # Register user
    reg_response = requests.post(reg_url, json=test_user)
    assert reg_response.status_code == 201, f"User registration failed: {reg_response.text}"
    
    # Login user
    login_payload = {
        "username": test_user["username"],
        "password": test_user["password"]
    }
    login_response = requests.post(login_url, json=login_payload)
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    
    login_data = login_response.json()
    required_fields = {
        "access_token": str,
        "refresh_token": str,
        "token_type": str,
        "expires_at": str,  # ISO datetime string
        "user_id": str,     # UUID string
        "username": str,
        "email": str,
        "first_name": str,
        "last_name": str,
        "is_active": bool,
        "is_verified": bool
    }
    
    for field, expected_type in required_fields.items():
        assert field in login_data, f"Missing field: {field}"
        assert isinstance(login_data[field], expected_type), f"Field {field} has wrong type. Expected {expected_type}, got {type(login_data[field])}"
    
    assert login_data["token_type"].lower() == "bearer", "Token type should be 'bearer'"
    assert len(login_data["access_token"]) > 0, "Access token should not be empty"
    assert len(login_data["refresh_token"]) > 0, "Refresh token should not be empty"
    assert login_data["username"] == test_user["username"]
    assert login_data["email"] == test_user["email"]
    assert login_data["first_name"] == test_user["first_name"]
    assert login_data["last_name"] == test_user["last_name"]
    assert login_data["is_active"] is True
    
    expires_at = _parse_datetime(login_data["expires_at"])
    current_time = datetime.now(timezone.utc)
    assert expires_at.tzinfo is not None, "expires_at should be timezone-aware"
    assert current_time.tzinfo is not None, "current_time should be timezone-aware"
    assert expires_at > current_time, "Token expiration should be in the future"

# ---------------------------------------------------------------------------
# Calculations Endpoints Integration Tests
# ---------------------------------------------------------------------------
# Note: All calculation creation requests now use the /calculations endpoint (not /calculations/add)
def test_create_calculation_addition(base_url: str):
    user_data = {
        "first_name": "Calc",
        "last_name": "Adder",
        "email": f"calc.adder{uuid4()}@example.com",
        "username": f"calc_adder_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    token_data = register_and_login(base_url, user_data)
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{base_url}/calculations"
    payload = {
        "type": "addition",
        "inputs": [10.5, 3, 2],
        "user_id": "ignored"
    }
    response = requests.post(url, json=payload, headers=headers)
    assert response.status_code == 201, f"Addition calculation creation failed: {response.text}"
    data = response.json()
    assert "result" in data and data["result"] == 15.5, f"Expected result 15.5, got {data.get('result')}"

def test_create_calculation_subtraction(base_url: str):
    user_data = {
        "first_name": "Calc",
        "last_name": "Subtractor",
        "email": f"calc.sub{uuid4()}@example.com",
        "username": f"calc_sub_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    token_data = register_and_login(base_url, user_data)
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{base_url}/calculations"
    payload = {
        "type": "subtraction",
        "inputs": [10, 3, 2],
        "user_id": "ignored"
    }
    response = requests.post(url, json=payload, headers=headers)
    assert response.status_code == 201, f"Subtraction calculation creation failed: {response.text}"
    data = response.json()
    # Expected result: 10 - 3 - 2 = 5
    assert "result" in data and data["result"] == 5, f"Expected result 5, got {data.get('result')}"

def test_create_calculation_multiplication(base_url: str):
    user_data = {
        "first_name": "Calc",
        "last_name": "Multiplier",
        "email": f"calc.mult{uuid4()}@example.com",
        "username": f"calc_mult_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    token_data = register_and_login(base_url, user_data)
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{base_url}/calculations"
    payload = {
        "type": "multiplication",
        "inputs": [2, 3, 4],
        "user_id": "ignored"
    }
    response = requests.post(url, json=payload, headers=headers)
    assert response.status_code == 201, f"Multiplication calculation creation failed: {response.text}"
    data = response.json()
    # Expected result: 2 * 3 * 4 = 24
    assert "result" in data and data["result"] == 24, f"Expected result 24, got {data.get('result')}"

def test_create_calculation_division(base_url: str):
    user_data = {
        "first_name": "Calc",
        "last_name": "Divider",
        "email": f"calc.div{uuid4()}@example.com",
        "username": f"calc_div_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    token_data = register_and_login(base_url, user_data)
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{base_url}/calculations"
    payload = {
        "type": "division",
        "inputs": [100, 2, 5],
        "user_id": "ignored"
    }
    response = requests.post(url, json=payload, headers=headers)
    assert response.status_code == 201, f"Division calculation creation failed: {response.text}"
    data = response.json()
    # Expected result: 100 / 2 / 5 = 10
    assert "result" in data and data["result"] == 10, f"Expected result 10, got {data.get('result')}"

def test_list_get_update_delete_calculation(base_url: str):
    user_data = {
        "first_name": "Calc",
        "last_name": "CRUD",
        "email": f"calc.crud{uuid4()}@example.com",
        "username": f"calc_crud_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    token_data = register_and_login(base_url, user_data)
    access_token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # Create a calculation (e.g., multiplication)
    create_url = f"{base_url}/calculations"
    payload = {
        "type": "multiplication",
        "inputs": [3, 4],
        "user_id": "ignored"
    }
    create_response = requests.post(create_url, json=payload, headers=headers)
    assert create_response.status_code == 201, f"Calculation creation failed: {create_response.text}"
    calc = create_response.json()
    calc_id = calc["id"]
    
    # List calculations
    list_url = f"{base_url}/calculations"
    list_response = requests.get(list_url, headers=headers)
    assert list_response.status_code == 200, f"List calculations failed: {list_response.text}"
    calc_list = list_response.json()
    assert any(c["id"] == calc_id for c in calc_list), "Created calculation not found in list"
    
    # Get calculation by ID
    get_url = f"{base_url}/calculations/{calc_id}"
    get_response = requests.get(get_url, headers=headers)
    assert get_response.status_code == 200, f"Get calculation failed: {get_response.text}"
    get_calc = get_response.json()
    assert get_calc["id"] == calc_id, "Mismatch in calculation id"
    
    # Update calculation: change inputs (e.g., from [3,4] to [5,6])
    update_url = f"{base_url}/calculations/{calc_id}"
    update_payload = {"inputs": [5, 6]}
    update_response = requests.put(update_url, json=update_payload, headers=headers)
    assert update_response.status_code == 200, f"Update calculation failed: {update_response.text}"
    updated_calc = update_response.json()
    # For multiplication, expected result = 5 * 6 = 30
    expected_result = 30
    assert updated_calc["result"] == expected_result, f"Expected updated result {expected_result}, got {updated_calc['result']}"
    
    # Delete calculation
    delete_url = f"{base_url}/calculations/{calc_id}"
    delete_response = requests.delete(delete_url, headers=headers)
    assert delete_response.status_code == 204, f"Delete calculation failed: {delete_response.text}"
    
    # Verify deletion: GET should return 404
    get_response_after_delete = requests.get(get_url, headers=headers)
    assert get_response_after_delete.status_code == 404, "Expected 404 after deletion"

# ---------------------------------------------------------------------------
# Direct Model Tests for Calculation Operations
# ---------------------------------------------------------------------------
def test_model_addition():
    dummy_user_id = uuid4()
    calc = Calculation.create("addition", dummy_user_id, [1, 2, 3])
    result = calc.get_result()
    assert result == 6, f"Addition result incorrect: expected 6, got {result}"

def test_model_subtraction():
    dummy_user_id = uuid4()
    calc = Calculation.create("subtraction", dummy_user_id, [10, 3, 2])
    result = calc.get_result()
    assert result == 5, f"Subtraction result incorrect: expected 5, got {result}"

def test_model_multiplication():
    dummy_user_id = uuid4()
    calc = Calculation.create("multiplication", dummy_user_id, [2, 3, 4])
    result = calc.get_result()
    assert result == 24, f"Multiplication result incorrect: expected 24, got {result}"

def test_model_division():
    dummy_user_id = uuid4()
    calc = Calculation.create("division", dummy_user_id, [100, 2, 5])
    result = calc.get_result()
    assert result == 10, f"Division result incorrect: expected 10, got {result}"
    
    # Test division by zero error
    with pytest.raises(ValueError):
        calc_zero = Calculation.create("division", dummy_user_id, [100, 0])
        calc_zero.get_result()


# ---------------------------------------------------------------------------
# BREAD UI Tests (Playwright): positive and negative scenarios
# ---------------------------------------------------------------------------
# Users and calculations are created through the API for speed; everything being
# verified is driven through the real pages and forms in a browser.
VIEW_URL = re.compile(r".*/dashboard/view/[0-9a-f-]{36}$")
EDIT_URL = re.compile(r".*/dashboard/edit/[0-9a-f-]{36}$")
DASHBOARD_URL = re.compile(r".*/dashboard$")
LOGIN_URL = re.compile(r".*/login$")


def create_user(base_url: str) -> dict:
    '''Register a brand-new, uniquely named user and return its credentials.'''
    suffix = uuid4().hex[:12]
    user_data = {
        "first_name": "E2E",
        "last_name": "Tester",
        "email": f"e2e_{suffix}@example.com",
        "username": f"e2e_{suffix}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }
    register_and_login(base_url, user_data)  # asserts that register (201) and login (200) work
    return user_data


def login_api(base_url: str, user: dict) -> str:
    '''Log in through the API and return the JWT access token.'''
    response = requests.post(
        f"{base_url}/auth/login",
        json={"username": user["username"], "password": user["password"]},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["access_token"]


def create_calculation_api(base_url: str, token: str, calc_type: str, inputs: list) -> dict:
    '''Create a calculation through the API and return the response body.'''
    response = requests.post(
        f"{base_url}/calculations",
        json={"type": calc_type, "inputs": inputs},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201, f"Create calculation failed: {response.text}"
    return response.json()


def get_calculation_api(base_url: str, token: str, calc_id: str) -> requests.Response:
    return requests.get(f"{base_url}/calculations/{calc_id}", headers={"Authorization": f"Bearer {token}"})


@pytest.fixture
def user(base_url):
    '''A freshly registered user (credentials dict).'''
    return create_user(base_url)


def ui_login(page: Page, base_url: str, user: dict) -> None:
    '''Log in through the real login form and wait for the dashboard.'''
    page.goto(f"{base_url}/login")
    page.fill("#username", user["username"])
    page.fill("#password", user["password"])
    page.click("#loginForm button[type=submit]")
    page.wait_for_url(DASHBOARD_URL)


@pytest.fixture
def logged_in(page: Page, base_url, user):
    '''A browser page that is already logged in as `user` and sitting on the dashboard.'''
    ui_login(page, base_url, user)
    expect(page.locator("#calculationsTable")).to_be_visible()
    return page


def add_calculation_ui(page: Page, calc_type: str, inputs: str) -> None:
    '''Fill in and submit the dashboard 'New Calculation' form.'''
    page.select_option("#calcType", calc_type)
    page.fill("#calcInputs", inputs)
    page.click("#calculationForm button[type=submit]")


def row_for(page: Page, inputs_text: str):
    '''
    The history-table row whose *Inputs* cell is exactly `inputs_text` (e.g. "1, 2, 3").

    Matching the whole cell, rather than any text in the row, avoids false matches against
    other cells such as the date ("Dec 20, 2026").
    '''
    inputs_cell = page.locator(
        "td:nth-child(2)",
        has_text=re.compile(rf"^\s*{re.escape(inputs_text)}\s*$"),
    )
    return page.locator("#calculationsTable tr").filter(has=inputs_cell)


def expect_empty_history(page: Page) -> None:
    expect(page.get_by_text("No calculations found")).to_be_visible()


# ===========================================================================
# POSITIVE SCENARIOS
# ===========================================================================

# ---- Browse -----------------------------------------------------------------
def test_browse_lists_existing_calculations(page: Page, base_url, user):
    token = login_api(base_url, user)
    create_calculation_api(base_url, token, "addition", [1, 2, 3])
    create_calculation_api(base_url, token, "multiplication", [4, 5])

    ui_login(page, base_url, user)

    expect(row_for(page, "1, 2, 3")).to_have_count(1)
    expect(row_for(page, "4, 5")).to_have_count(1)
    expect(row_for(page, "1, 2, 3")).to_contain_text("6")
    expect(row_for(page, "4, 5")).to_contain_text("20")


# ---- Add --------------------------------------------------------------------
@pytest.mark.parametrize(
    "calc_type, inputs, expected_result",
    [
        ("addition", "1, 2, 3", "6"),
        ("subtraction", "10, 3, 2", "5"),
        ("multiplication", "2, 3, 4", "24"),
        ("division", "100, 2, 5", "10"),
        ("addition", "10.5, 3, 2", "15.5"),
        ("subtraction", "-4, -6", "2"),
        ("division", "0, 5", "0"),  # a zero *numerator* is valid
    ],
)
def test_add_calculation_shows_correct_result(logged_in: Page, calc_type, inputs, expected_result):
    add_calculation_ui(logged_in, calc_type, inputs)

    expect(logged_in.locator("#successMessage")).to_contain_text(f"Calculation complete: {expected_result}")

    # The new calculation appears in the history table with the right result.
    normalized_inputs = ", ".join(i.strip() for i in inputs.split(","))
    row = row_for(logged_in, normalized_inputs)
    expect(row).to_have_count(1)
    expect(row.locator("td").nth(2)).to_have_text(expected_result)


# ---- Read -------------------------------------------------------------------
def test_read_calculation_details_page(page: Page, base_url, user):
    token = login_api(base_url, user)
    created = create_calculation_api(base_url, token, "subtraction", [10, 3, 2])
    ui_login(page, base_url, user)

    row_for(page, "10, 3, 2").get_by_role("link", name="View").click()

    page.wait_for_url(VIEW_URL)
    expect(page.locator("#calculationCard")).to_be_visible()
    details = page.locator("#calcDetails")
    expect(details.locator(".text-3xl")).to_have_text("5")
    expect(details).to_contain_text("subtraction", ignore_case=True)
    expect(details).to_contain_text("10, 3, 2")
    expect(details).to_contain_text(created["id"])


# ---- Edit -------------------------------------------------------------------
def test_edit_calculation_updates_result_and_persists(page: Page, base_url, user):
    token = login_api(base_url, user)
    created = create_calculation_api(base_url, token, "multiplication", [2, 3])
    ui_login(page, base_url, user)

    row_for(page, "2, 3").get_by_role("link", name="Edit").click()
    page.wait_for_url(EDIT_URL)

    # Form is pre-populated; operation type is read-only.
    expect(page.locator("#editCard")).to_be_visible()
    expect(page.locator("#calcInputs")).to_have_value("2, 3")
    expect(page.locator("#calcType")).to_have_attribute("readonly", "")

    # The live preview recalculates as the user types.
    page.fill("#calcInputs", "5, 6")
    expect(page.locator("#previewResult")).to_contain_text("30")

    page.click("#editCalculationForm button[type=submit]")

    # Saving redirects to the read page showing the new values.
    page.wait_for_url(VIEW_URL)
    expect(page.locator("#calcDetails .text-3xl")).to_have_text("30")
    expect(page.locator("#calcDetails")).to_contain_text("5, 6")

    # Persisted in the database (checked via the API, not just the DOM) ...
    body = get_calculation_api(base_url, token, created["id"]).json()
    assert body["inputs"] == [5, 6]
    assert body["result"] == 30

    # ... and visible in Browse after a fresh load.
    page.goto(f"{base_url}/dashboard")
    expect(row_for(page, "5, 6")).to_contain_text("30")
    expect(row_for(page, "2, 3")).to_have_count(0)


# ---- Delete -----------------------------------------------------------------
def test_delete_calculation_from_dashboard(page: Page, base_url, user):
    token = login_api(base_url, user)
    doomed = create_calculation_api(base_url, token, "addition", [7, 8])
    create_calculation_api(base_url, token, "addition", [100, 200])  # must survive
    ui_login(page, base_url, user)

    page.once("dialog", lambda dialog: dialog.accept())
    row_for(page, "7, 8").locator("button.delete-calc").click()

    expect(page.locator("#successMessage")).to_contain_text("deleted")
    expect(row_for(page, "7, 8")).to_have_count(0)

    # Only the targeted calculation is gone.
    expect(row_for(page, "100, 200")).to_have_count(1)
    assert get_calculation_api(base_url, token, doomed["id"]).status_code == 404


def test_delete_works_when_clicking_the_trash_icon(page: Page, base_url, user):
    '''
    Regression test. Clicking the <svg> icon inside the Delete button (rather than its text)
    used to throw "Cannot set properties of null" in the click handler, so the DELETE request
    was never sent and the button stayed stuck on "Deleting...".
    '''
    token = login_api(base_url, user)
    doomed = create_calculation_api(base_url, token, "addition", [12, 13])
    ui_login(page, base_url, user)

    page.once("dialog", lambda dialog: dialog.accept())
    row_for(page, "12, 13").locator("button.delete-calc svg").click()

    expect(page.locator("#successMessage")).to_contain_text("deleted")
    expect(row_for(page, "12, 13")).to_have_count(0)
    assert get_calculation_api(base_url, token, doomed["id"]).status_code == 404


def test_delete_calculation_from_view_page(page: Page, base_url, user):
    token = login_api(base_url, user)
    created = create_calculation_api(base_url, token, "division", [9, 3])
    ui_login(page, base_url, user)

    row_for(page, "9, 3").get_by_role("link", name="View").click()
    page.wait_for_url(VIEW_URL)

    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#deleteBtn")

    page.wait_for_url(DASHBOARD_URL)
    expect_empty_history(page)
    assert get_calculation_api(base_url, token, created["id"]).status_code == 404


# ===========================================================================
# NEGATIVE SCENARIOS - invalid input (client-side validation)
# ===========================================================================
@pytest.mark.parametrize(
    "calc_type, inputs, expected_message",
    [
        ("addition", "5", "at least two"),
        ("addition", "", "at least two"),
        ("addition", "5, abc", "not a valid number"),
        ("multiplication", "5abc, 3", "not a valid number"),
        ("division", "10, 0", "Division by zero"),
        ("division", "10, 2, 0", "Division by zero"),
    ],
)
def test_add_form_rejects_invalid_input(logged_in: Page, calc_type, inputs, expected_message):
    add_calculation_ui(logged_in, calc_type, inputs)

    expect(logged_in.locator("#errorAlert")).to_be_visible()
    expect(logged_in.locator("#errorMessage")).to_contain_text(expected_message)

    # Nothing was created.
    expect_empty_history(logged_in)


@pytest.mark.parametrize(
    "calc_type, original, bad_input, expected_message",
    [
        ("addition", [1, 2], "7", "at least two"),
        ("addition", [1, 2], "5abc, 2", "not a valid number"),
        ("division", [10, 2], "10, 0", "Division by zero"),
    ],
)
def test_edit_form_rejects_invalid_input(
    page: Page, base_url, user, calc_type, original, bad_input, expected_message
):
    token = login_api(base_url, user)
    created = create_calculation_api(base_url, token, calc_type, original)
    ui_login(page, base_url, user)

    page.goto(f"{base_url}/dashboard/edit/{created['id']}")
    expect(page.locator("#editCard")).to_be_visible()
    page.fill("#calcInputs", bad_input)
    page.click("#editCalculationForm button[type=submit]")

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text(expected_message)

    # The stored calculation is unchanged.
    body = get_calculation_api(base_url, token, created["id"]).json()
    assert body["inputs"] == original


# ===========================================================================
# NEGATIVE SCENARIOS - authentication / unauthorized access
# ===========================================================================
def test_wrong_password_shows_error_and_stays_on_login(page: Page, base_url, user):
    page.goto(f"{base_url}/login")
    page.fill("#username", user["username"])
    page.fill("#password", "WrongPassword123!")
    page.click("#loginForm button[type=submit]")

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("Invalid username or password")
    expect(page).to_have_url(LOGIN_URL)


@pytest.mark.parametrize(
    "path",
    [
        "/dashboard",
        f"/dashboard/view/{uuid4()}",
        f"/dashboard/edit/{uuid4()}",
    ],
)
def test_protected_pages_redirect_to_login_when_logged_out(page: Page, base_url, path):
    page.goto(f"{base_url}{path}")
    page.wait_for_url(LOGIN_URL)


def test_invalid_token_is_rejected_and_redirects_to_login(page: Page, base_url):
    # Put a bogus token in storage (must be on the app's origin first).
    page.goto(f"{base_url}/login")
    page.evaluate("localStorage.setItem('access_token', 'this.is.not-a-real-token')")

    page.goto(f"{base_url}/dashboard")

    page.wait_for_url(LOGIN_URL)
    assert page.evaluate("localStorage.getItem('access_token')") is None


# ===========================================================================
# NEGATIVE SCENARIOS - another user's data / missing records
# ===========================================================================
def test_browse_only_shows_the_logged_in_users_calculations(page: Page, base_url):
    owner = create_user(base_url)
    other = create_user(base_url)
    create_calculation_api(base_url, login_api(base_url, owner), "addition", [111, 222])

    ui_login(page, base_url, other)

    expect_empty_history(page)
    expect(page.get_by_text("111, 222")).to_have_count(0)


@pytest.mark.parametrize(
    "page_path, error_state_id",
    [("view", "#errorState"), ("edit", "#errorState")],
)
def test_user_cannot_open_another_users_calculation(page: Page, base_url, page_path, error_state_id):
    owner = create_user(base_url)
    intruder = create_user(base_url)
    victim_calc = create_calculation_api(base_url, login_api(base_url, owner), "addition", [3141, 5926])

    ui_login(page, base_url, intruder)
    page.goto(f"{base_url}/dashboard/{page_path}/{victim_calc['id']}")

    expect(page.locator(error_state_id)).to_be_visible()
    expect(page.locator(error_state_id)).to_contain_text("Not Found")
    # Nothing about the owner's calculation leaked into the page (distinctive numbers
    # so a coincidental match elsewhere on the page is impossible).
    expect(page.locator("body")).not_to_contain_text("3141")
    expect(page.locator("body")).not_to_contain_text("9067")  # the result, 3141 + 5926


@pytest.mark.parametrize("page_path", ["view", "edit"])
@pytest.mark.parametrize(
    "calc_id",
    [str(uuid4()), "not-a-uuid"],
    ids=["nonexistent-uuid", "malformed-id"],
)
def test_missing_or_malformed_calculation_shows_error_state(
    logged_in: Page, base_url, page_path, calc_id
):
    logged_in.goto(f"{base_url}/dashboard/{page_path}/{calc_id}")
    expect(logged_in.locator("#errorState")).to_be_visible()
