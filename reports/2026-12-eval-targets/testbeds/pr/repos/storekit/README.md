# storekit

The storage and input layer of a small web service: safe file paths, a key-value table in SQLite, a SELECT builder,
a config file reader, an arithmetic evaluator for user-typed formulas, form checks, running programs and unpacking
uploads. Most of what these functions get comes from users. Standard library only.

    python3 -m pytest -q tests
