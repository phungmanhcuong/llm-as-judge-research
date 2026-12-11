"""The files here are the hidden tests of the testbed items. Each runs against a temporary copy of its base
snapshot with the item's diff applied (build.py); none runs against this repository, so pytest started at the
repository root does not collect them. (The empty __init__.py keeps this module's name apart from
tests/conftest.py.)"""

collect_ignore_glob = ["test_*.py"]
