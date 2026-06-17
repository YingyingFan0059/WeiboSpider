from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class WeiboPost:
    wid: str
    uid: str = ""
    screen_name: str = ""
    publish_time: str = ""
    text: str = ""
    source: str = ""
    weibo_link: str = ""
    like_count: int | str = ""
    comment_count: int | str = ""
    forward_count: int | str = ""
    image_urls: list[str] = field(default_factory=list)
    video_url: str = ""
    raw: dict[str, Any] | None = field(default=None, repr=False)

    def to_row(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("raw", None)
        return data
