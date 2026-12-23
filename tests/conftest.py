"""Shared fixtures for tests that create Tk windows."""

import gc

import pytest


@pytest.fixture
def collect_tk_objects():
    """Finalize widget cycles on the Tk thread before the next test starts workers."""
    yield
    gc.collect()
