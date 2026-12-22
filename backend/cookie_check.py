
import httpx
from getpass import getpass

email = input("Enter your verified email: ")
password = getpass("Enter your PlacementPilot password: ")

with httpx.Client() as client:
    login = client.post(
        "http://127.0.0.1:8000/api/auth/login",
        json={"email": email, "password": password},
    )

    print("\nLogin status:", login.status_code)

    if login.status_code != 200:
        raise SystemExit("Login failed.")

    print("Refresh cookie received:", "placementpilot_refresh" in client.cookies)

    refresh = client.post(
        "http://127.0.0.1:8000/api/auth/refresh"
    )

    print("\nRefresh status:", refresh.status_code)

    if refresh.status_code != 200:
        raise SystemExit("Refresh failed.")

    print("Cookie after refresh:", "placementpilot_refresh" in client.cookies)

    logout = client.post(
        "http://127.0.0.1:8000/api/auth/logout"
    )

    print("\nLogout status:", logout.status_code)
    print("Logout response:", logout.json())
    print("Cookie after logout:", "placementpilot_refresh" in client.cookies)

    refresh_after_logout = client.post(
        "http://127.0.0.1:8000/api/auth/refresh"
    )

    print("\nRefresh after logout status:", refresh_after_logout.status_code)
    print("Refresh after logout response:", refresh_after_logout.json())
