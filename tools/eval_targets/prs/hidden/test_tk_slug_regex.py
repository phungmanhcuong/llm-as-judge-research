from textkit.slug import slugify


def test_a_slug_has_only_a_to_z_digits_and_hyphens():
    assert slugify("snake_case name") == "snake-case-name"
    assert slugify("Cr\u00e8me br\u00fbl\u00e9e") == "cr-me-br-l-e"
    assert slugify("__init__.py") == "init-py"
