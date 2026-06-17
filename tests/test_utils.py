from weibo_spider.utils import id_to_mid, mid_to_id, strip_html


def test_mid_conversion_roundtrip():
    identifier = "4467107636950632"
    assert mid_to_id(id_to_mid(identifier)) == identifier


def test_strip_html():
    assert strip_html("<p>hello<br>微博</p>") == "hello微博"
