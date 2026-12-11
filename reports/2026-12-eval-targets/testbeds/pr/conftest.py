"""The base snapshots under repos/ carry their own test suites; build.py runs those in temporary copies. They are
not part of this repository's suite, so pytest started at the repository root does not collect them. (The empty
__init__.py beside this file keeps its module name apart from tests/conftest.py.)"""

collect_ignore_glob = ["repos/*"]
