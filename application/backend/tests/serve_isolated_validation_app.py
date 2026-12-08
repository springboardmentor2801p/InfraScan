"""Run the clearly named, in-memory test fixture for manual browser checks.

This does not read or write the configured PostgreSQL database.
"""
import uvicorn

from test_tasks17_21_api import TaskApiIntegrationTests
import main


if __name__ == "__main__":
    fixture = TaskApiIntegrationTests()
    fixture.setUp()
    fixture.client.close()
    print("Serving isolated TEST-only SQLite fixture at http://127.0.0.1:8000")
    uvicorn.run(main.app, host="127.0.0.1", port=8000, log_level="warning")
