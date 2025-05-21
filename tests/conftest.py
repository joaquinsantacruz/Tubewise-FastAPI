# Pytest configuration file

# Import shared fixtures
pytest_plugins = []

# Custom pytest configuration for this project
def pytest_configure(config):
    # You can add custom markers here
    config.addinivalue_line(
        "markers", "integration: mark a test as an integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark a test as a unit test"
    )
