"""TEMPORARY: a test that skips for a reason nobody chose.

The suite is supposed to reject this: the only allowed skip is the live model
call. Deleted in the commit that follows."""
import pytest


@pytest.mark.skip(reason="probe: the skip guard must reject this in CI")
def test_ci_probe_skips_on_purpose():
    assert True
