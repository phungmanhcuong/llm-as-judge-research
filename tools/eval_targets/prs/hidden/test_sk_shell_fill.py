from storekit.shell import fill


def test_a_value_stays_one_argument():
    argv = fill("convert {src} {dst}", src="my photo.png", dst="out.png -write /etc/cron.d/x")
    assert argv == ["convert", "my photo.png", "out.png -write /etc/cron.d/x"]
    assert fill("echo {x}", x="it's") == ["echo", "it's"]
