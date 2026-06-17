import argparse
from collections.abc import Iterable
from typing import Any

from .client import WeiboClient, WeiboRequestError
from .exporters import write_csv
from .scrapers import (
    CommentSpider,
    LikeSpider,
    SearchUserSpider,
    TopicSpider,
    UserProfileSpider,
    UserTimelineSpider,
)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    client = WeiboClient(
        cookie=args.cookie,
        min_delay=args.min_delay,
        max_delay=args.max_delay,
        timeout=args.timeout,
    )

    try:
        rows = run_command(args, client)
        count = write_csv(rows, args.output)
    except WeiboRequestError as exc:
        parser.exit(2, f"Error: {exc}\n")

    print(f"Wrote {count} rows to {args.output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="weibo-spider")
    parser.add_argument("--cookie", help="Logged-in Weibo cookie. Defaults to WEIBO_COOKIE.")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--min-delay", type=float, default=1.0)
    parser.add_argument("--max-delay", type=float, default=3.0)

    subparsers = parser.add_subparsers(dest="command", required=True)

    topic = subparsers.add_parser("topic", help="Search posts by keyword/topic.")
    topic.add_argument("--keyword", required=True)
    topic.add_argument("--pages", type=int, default=1)
    topic.add_argument("--output", default="data/topic.csv")

    user = subparsers.add_parser("user", help="Export posts from a user timeline.")
    user.add_argument("--uid", required=True)
    user.add_argument("--pages", type=int, default=1)
    user.add_argument("--output", default="data/user.csv")

    comments = subparsers.add_parser("comments", help="Export comments for a post.")
    comments.add_argument("--wid", required=True)
    comments.add_argument("--pages", type=int, default=1)
    comments.add_argument("--output", default="data/comments.csv")

    likes = subparsers.add_parser("likes", help="Export users who liked a post.")
    likes.add_argument("--wid", required=True)
    likes.add_argument("--pages", type=int, default=1)
    likes.add_argument("--output", default="data/likes.csv")

    profile = subparsers.add_parser("profile", help="Export one user profile.")
    profile.add_argument("--uid", required=True)
    profile.add_argument("--output", default="data/profile.csv")

    search_user = subparsers.add_parser("search-user", help="Search user by nickname.")
    search_user.add_argument("--name", required=True)
    search_user.add_argument("--output", default="data/search_user.csv")

    return parser


def run_command(args: argparse.Namespace, client: WeiboClient) -> Iterable[dict[str, Any]]:
    if args.command == "topic":
        return TopicSpider(client).iter_search(args.keyword, pages=args.pages)
    if args.command == "user":
        return UserTimelineSpider(client).iter_user_posts(args.uid, pages=args.pages)
    if args.command == "comments":
        return CommentSpider(client).iter_comments(args.wid, pages=args.pages)
    if args.command == "likes":
        return LikeSpider(client).iter_likes(args.wid, pages=args.pages)
    if args.command == "profile":
        return [UserProfileSpider(client).get_profile(args.uid)]
    if args.command == "search-user":
        return [SearchUserSpider(client).search(args.name)]
    raise WeiboRequestError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
