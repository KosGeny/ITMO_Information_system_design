"""Конфигурация pytest."""
import pytest


def pytest_configure(config):
    """Настройка pytest."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
