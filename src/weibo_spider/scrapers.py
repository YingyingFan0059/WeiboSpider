from typing import Any, Iterable
from urllib.parse import urlencode

from lxml import html

from .client import WeiboClient, WeiboRequestError
from .models import WeiboPost
from .utils import mid_to_id, parse_weibo_time, strip_html


class TopicSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def iter_search(self, keyword: str, pages: int = 1) -> Iterable[dict[str, Any]]:
        for page in range(1, pages + 1):
            params = {
                "containerid": f"100103type=1&q=#{keyword}#",
                "page_type": "searchall",
                "page": page,
            }
            data = self.client.get_json(
                "https://m.weibo.cn/api/container/getIndex",
                params=params,
                headers={"Host": "m.weibo.cn"},
            )
            cards = data.get("data", {}).get("cards") or []
            if not cards:
                break
            yielded = 0
            for card in cards:
                for post in _extract_mblogs(card):
                    yielded += 1
                    yield _post_from_mblog(post).to_row()
            if yielded == 0:
                break
            self.client.sleep()


class UserTimelineSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def iter_user_posts(self, uid: str, pages: int = 1) -> Iterable[dict[str, Any]]:
        params: dict[str, Any] = {"uid": uid, "page": 1, "feature": 0}
        since_id = ""
        for page in range(1, pages + 1):
            params["page"] = page
            if since_id:
                params["since_id"] = since_id
            data = self.client.get_json(
                "https://weibo.com/ajax/statuses/mymblog",
                params=params,
                require_cookie=True,
            )
            if data.get("ok") == -100:
                raise WeiboRequestError("Cookie expired or rejected by Weibo.")
            posts = data.get("data", {}).get("list") or []
            if not posts:
                break
            for item in posts:
                yield _post_from_mblog(item).to_row()
            since_id = str(data.get("data", {}).get("since_id") or "")
            self.client.sleep()


class CommentSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def iter_comments(self, wid: str, pages: int = 1) -> Iterable[dict[str, Any]]:
        long_id = wid if wid.isdigit() else mid_to_id(wid)
        max_id = ""
        max_id_type = 0
        for _ in range(pages):
            params: dict[str, Any] = {"id": long_id, "mid": long_id, "max_id_type": max_id_type}
            if max_id:
                params["max_id"] = max_id
            data = self.client.get_json(
                "https://m.weibo.cn/comments/hotflow",
                params=params,
                headers={"Referer": f"https://m.weibo.cn/detail/{long_id}"},
                require_cookie=True,
            )
            payload = data.get("data") or {}
            comments = payload.get("data") or []
            if not comments:
                break
            for item in comments:
                yield _comment_row(item, root_wid=long_id)
                for child in item.get("comments") or []:
                    row = _comment_row(child, root_wid=long_id)
                    row["parent_comment_id"] = item.get("id", "")
                    yield row
            max_id = str(payload.get("max_id") or "")
            max_id_type = payload.get("max_id_type") or 0
            if not max_id or max_id == "0":
                break
            self.client.sleep()


class LikeSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def iter_likes(self, wid: str, pages: int = 1) -> Iterable[dict[str, Any]]:
        for page in range(1, pages + 1):
            data = self.client.get_json(
                "https://m.weibo.cn/api/attitudes/show",
                params={"id": wid, "page": page},
                headers={"Referer": f"https://m.weibo.cn/detail/{wid}"},
                require_cookie=True,
            )
            likes = data.get("data", {}).get("data") or []
            if not likes:
                break
            for item in likes:
                user = item.get("user") or {}
                yield {
                    "like_id": item.get("id", ""),
                    "publish_time": parse_weibo_time(item.get("created_at")),
                    "uid": user.get("id") or user.get("idstr", ""),
                    "screen_name": user.get("screen_name", ""),
                    "user_link": f"https://weibo.com/u/{user.get('id', '')}",
                    "source": strip_html(item.get("source", "")),
                    "verified_type": user.get("verified_type", ""),
                }
            self.client.sleep()


class UserProfileSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def get_profile(self, uid: str) -> dict[str, Any]:
        if not uid.isdigit():
            uid = self.resolve_custom_uid(uid)
        data = self.client.get_json(
            "https://weibo.com/ajax/profile/detail",
            params={"uid": uid},
            require_cookie=True,
        )
        profile = data.get("data") or {}
        followers = profile.get("followers") or {}
        education = profile.get("education") or {}
        credit = profile.get("sunshine_credit") or {}
        return {
            "uid": uid,
            "user_link": f"https://weibo.com/u/{uid}",
            "location": profile.get("location", ""),
            "gender": profile.get("gender", ""),
            "birthday": profile.get("birthday", ""),
            "created_at": profile.get("created_at", ""),
            "description": profile.get("description", ""),
            "followers_num": followers.get("total_number", ""),
            "school": education.get("school", ""),
            "sunshine_credit_level": credit.get("level", ""),
        }

    def resolve_custom_uid(self, custom: str) -> str:
        data = self.client.get_json(
            "https://weibo.com/ajax/profile/info",
            params={"custom": custom},
            require_cookie=True,
        )
        uid = data.get("data", {}).get("user", {}).get("id")
        if not uid:
            raise WeiboRequestError(f"Cannot resolve uid for {custom!r}.")
        return str(uid)


class SearchUserSpider:
    def __init__(self, client: WeiboClient) -> None:
        self.client = client

    def search(self, name: str) -> dict[str, Any]:
        response = self.client.get(
            "https://s.weibo.com/user",
            params={"q": name, "Refer": "weibo_user"},
            require_cookie=True,
        )
        document = html.fromstring(response.text)
        links = document.xpath('//div[starts-with(@class,"card card-user-b")]/div[@class="avator"]/a/@href')
        names = document.xpath('//div[starts-with(@class,"card card-user-b")]//a[@class="name"]/text()')
        if not links:
            raise WeiboRequestError(f"No user found for {name!r}.")
        uid = links[0].rstrip("/").split("/")[-1]
        return {
            "query": name,
            "uid": uid,
            "screen_name": names[0].strip() if names else "",
            "user_link": f"https://weibo.com/u/{uid}",
        }


def _extract_mblogs(card: dict[str, Any]) -> Iterable[dict[str, Any]]:
    if card.get("mblog"):
        yield card["mblog"]
    for item in card.get("card_group") or []:
        if isinstance(item, dict) and item.get("mblog"):
            yield item["mblog"]


def _post_from_mblog(item: dict[str, Any]) -> WeiboPost:
    user = item.get("user") or {}
    uid = str(user.get("id") or user.get("idstr") or "")
    mblogid = item.get("mblogid") or item.get("bid") or item.get("id", "")
    image_urls = [f"https://wx1.sinaimg.cn/large/{pid}.jpg" for pid in item.get("pic_ids") or []]
    video_url = _extract_video_url(item)
    text = item.get("text_raw") or strip_html(item.get("text"))
    return WeiboPost(
        wid=str(item.get("id") or item.get("mid") or ""),
        uid=uid,
        screen_name=user.get("screen_name", ""),
        publish_time=parse_weibo_time(item.get("created_at")),
        text=text,
        source=strip_html(item.get("source", "")),
        weibo_link=f"https://weibo.com/{uid}/{mblogid}" if uid and mblogid else "",
        like_count=item.get("attitudes_count", ""),
        comment_count=item.get("comments_count", ""),
        forward_count=item.get("reposts_count", ""),
        image_urls=image_urls,
        video_url=video_url or "",
        raw=item,
    )


def _extract_video_url(item: dict[str, Any]) -> str:
    media_info = (item.get("page_info") or {}).get("media_info") or {}
    return media_info.get("mp4_hd_url") or media_info.get("mp4_sd_url") or ""


def _comment_row(item: dict[str, Any], root_wid: str) -> dict[str, Any]:
    user = item.get("user") or {}
    return {
        "root_wid": root_wid,
        "comment_id": item.get("id", ""),
        "publish_time": parse_weibo_time(item.get("created_at")),
        "text": strip_html(item.get("text")),
        "like_count": item.get("like_count", item.get("liked_count", "")),
        "uid": user.get("id") or user.get("idstr", ""),
        "screen_name": user.get("screen_name", ""),
        "user_link": f"https://weibo.com/u/{user.get('id', '')}",
        "gender": user.get("gender", ""),
        "followers_count": user.get("followers_count", ""),
        "follow_count": user.get("follow_count", ""),
    }
