from textkit.slug import slugify, snake_case, title_case


def test_slugify_joins_words_with_hyphens():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("  Release 2.0 -- notes ") == "release-2-0-notes"
    assert slugify("") == "" and slugify("!!!") == ""


def test_title_case_capitalises_every_word():
    assert title_case("war and peace") == "War And Peace"
    assert title_case("iPhone review") == "IPhone Review"
    assert title_case("") == ""


def test_snake_case():
    assert snake_case("camelCaseName") == "camel_case_name"
    assert snake_case("Spaced words here") == "spaced_words_here"
    assert snake_case("HTTPServer2Go") == "httpserver2_go"
