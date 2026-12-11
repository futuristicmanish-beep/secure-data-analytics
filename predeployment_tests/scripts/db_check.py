import sys

try:
    from database.mongo_db import get_database

    database = get_database()
    result = database.command("ping")

    if result.get("ok") == 1.0:
        print("PASS: MongoDB ping succeeded.")
        sys.exit(0)

    print("FAIL: MongoDB ping returned an unexpected response.")
    sys.exit(1)

except Exception as error:
    print("FAIL: MongoDB connectivity check could not complete.")
    print(f"Details: {type(error).__name__}: {error}")
    print("Check your existing Streamlit secrets configuration and database availability.")
    sys.exit(1)
