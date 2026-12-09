"""Temporary: proves the pipeline goes red on a failing assertion. Deleted in the
commit that follows this one."""


def test_ci_probe_fails_on_purpose():
    assert 1 == 2, "this assertion is the red-proof for the CI pipeline"
