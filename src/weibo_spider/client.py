import os
import random
import time
from dataclasses import dataclass
from typing import Any

import requests


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


class WeiboRequestError(RuntimeError):
    pass


@dataclass
class WeiboClient:
    cookie: str | None = None
    timeout: float = 15
    min_delay: float = 1.0
    max_delay: float = 3.0
    retries: int = 3
    user_agent: str = DEFAULT_USER_AGENT

    def __post_init__(self) -> None:
        self.cookie = self.cookie or os.getenv("WEIBO_COOKIE")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.user_agent,
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )
        if self.cookie:
            self.session.headers.update({"Cookie": self.cookie})

    def require_cookie(self) -> None:
        if not self.cookie:
            raise WeiboRequestError("This endpoint requires a logged-in Weibo cookie.")

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        require_cookie: bool = False,
    ) -> requests.Response:
        if require_cookie:
            self.require_cookie()

        last_error: Exception | None = None
        for attempt in range(1, self.retries + 1):
            if attempt > 1:
                time.sleep(self._delay(attempt))
            try:
                response = self.session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )
                if "visitor.passport.weibo" in response.url:
                    raise WeiboRequestError("This endpoint requires a logged-in Weibo cookie.")
                if response.status_code in {401, 403, 418, 429}:
                    raise WeiboRequestError(
                        f"Weibo rejected the request with HTTP {response.status_code}: {response.url}"
                    )
                response.raise_for_status()
                return response
            except (requests.RequestException, WeiboRequestError) as exc:
                last_error = exc

        raise WeiboRequestError(str(last_error))

    def get_json(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        require_cookie: bool = False,
    ) -> dict[str, Any]:
        response = self.get(
            url,
            params=params,
            headers=headers,
            require_cookie=require_cookie,
        )
        try:
            return response.json()
        except ValueError as exc:
            raise WeiboRequestError(f"Invalid JSON from {response.url}") from exc

    def sleep(self) -> None:
        time.sleep(random.uniform(self.min_delay, self.max_delay))

    def _delay(self, attempt: int) -> float:
        return min(30.0, random.uniform(self.min_delay, self.max_delay) * attempt)
