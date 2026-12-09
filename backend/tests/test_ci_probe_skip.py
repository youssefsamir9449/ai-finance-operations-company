"""Temporary: proves the pipeline goes red when a test skips for a reason nobody
chose. Deleted in the commit that follows this one."""
import pytest


@pytest.mark.skip(reason="probe: an unexpected skip must fail the CI session")
def test_ci_probe_skips_on_purpose():
    assert True
