from storekit.config import parse_config


def test_a_value_may_contain_equals_signs():
    config = parse_config("url = postgres://u@h/db?sslmode=require\ntoken = YWJjZA==\n")
    assert config == {"url": "postgres://u@h/db?sslmode=require", "token": "YWJjZA=="}
