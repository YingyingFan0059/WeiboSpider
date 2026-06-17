import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from lxml import html


BASE62_KEYS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    try:
        return html.fromstring(value).text_content().strip()
    except Exception:
        return re.sub(r"<[^>]+>", "", value).strip()


def parse_weibo_time(value: str | None) -> str:
    if not value:
        return ""

    value = strip_html(value).replace("来自", " 来自 ").split(" 来自 ")[0].strip()
    now = datetime.now()

    if "刚刚" in value:
        return now.strftime("%Y-%m-%d %H:%M:%S")
    if "分钟" in value:
        minutes = int(re.search(r"\d+", value).group())
        return (now - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
    if "小时" in value:
        hours = int(re.search(r"\d+", value).group())
        return (now - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    if value.startswith("今天"):
        return f"{now:%Y-%m-%d} {value[2:].strip()}:00"
    if "月" in value and "日" in value:
        match = re.search(r"(\d{1,2})月(\d{1,2})日\s*(\d{1,2}:\d{2})?", value)
        if match:
            month, day, clock = match.groups()
            return f"{now.year}-{int(month):02d}-{int(day):02d} {clock or '00:00'}:00"

    try:
        return parsedate_to_datetime(value).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value[: len(fmt)], fmt)
            return parsed.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return value


def mid_to_id(mid: str) -> str:
    result = ""
    for index in range(len(mid), 0, -4):
        start = max(index - 4, 0)
        chunk = str(base62_to_int(mid[start:index]))
        if start > 0:
            chunk = chunk.zfill(7)
        result = chunk + result
    return result


def id_to_mid(identifier: str) -> str:
    result = ""
    for index in range(len(identifier), 0, -7):
        start = max(index - 7, 0)
        result = int_to_base62(int(identifier[start:index])) + result
    return result


def base62_to_int(value: str) -> int:
    number = 0
    for char in value:
        number = number * 62 + BASE62_KEYS.index(char)
    return number


def int_to_base62(value: int) -> str:
    if value == 0:
        return "0"
    chars: list[str] = []
    while value:
        value, remainder = divmod(value, 62)
        chars.append(BASE62_KEYS[remainder])
    return "".join(reversed(chars))
