import pytest

from textkit.template import render


class Account:
    def __init__(self):
        self.name = "ann"
        self.password_hash = "s3cr3t-hash"


@pytest.mark.parametrize("field", ["account.password_hash", "account.__class__", "account.__dict__", "n.real",
                                   "n.__class__"])
def test_a_template_cannot_reach_object_attributes(field):
    with pytest.raises(KeyError):
        render("{{" + field + "}}", {"account": Account(), "n": 3})
