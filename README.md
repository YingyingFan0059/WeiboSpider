# Weibo Spider

一个轻量、可维护的微博数据采集工具。项目保留目前仍有维护价值的抓取路径，移除了废弃 GUI、样例数据和不再维护的旧脚本，统一为命令行工具和 Python 包。

> 微博接口经常变化，且大量数据需要登录 Cookie。本项目只做公开可访问数据和用户授权登录态下的数据导出，请遵守微博服务条款、robots 规则和当地法律法规，控制频率，不采集或传播敏感个人信息。

## 功能

- 关键词/话题搜索：基于 `m.weibo.cn/api/container/getIndex`。微博当前可能对匿名请求返回访客拦截页，建议配置 Cookie。
- 用户微博列表：基于 `weibo.com/ajax/statuses/mymblog`，需要登录 Cookie。
- 微博评论：基于 `m.weibo.cn/comments/hotflow`，需要登录 Cookie。
- 微博点赞用户：基于 `m.weibo.cn/api/attitudes/show`，需要登录 Cookie。
- 用户资料：基于 `weibo.com/ajax/profile/detail`，需要登录 Cookie。
- 昵称搜索用户：基于 `s.weibo.com/user`，需要登录 Cookie。
- CSV 导出，Excel 可直接打开。

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

也可以只安装依赖：

```bash
pip install -r requirements.txt
```

## Cookie 配置

推荐使用环境变量，避免把 Cookie 写进代码：

```powershell
$env:WEIBO_COOKIE="SUB=...; SINAGLOBAL=..."
```

也可以在命令中传入：

```bash
weibo-spider user --uid 2803301701 --cookie "SUB=...; SINAGLOBAL=..."
```

## 使用示例

抓取关键词微博：

```bash
weibo-spider topic --keyword "萝卜快跑" --pages 5 --output data/topic.csv
```

抓取用户微博：

```bash
weibo-spider user --uid 2803301701 --pages 3 --output data/user.csv
```

抓取微博评论：

```bash
weibo-spider comments --wid 4467107636950632 --pages 5 --output data/comments.csv
```

抓取点赞用户：

```bash
weibo-spider likes --wid 4467107636950632 --pages 5 --output data/likes.csv
```

抓取用户资料：

```bash
weibo-spider profile --uid 2803301701 --output data/profile.csv
```

搜索昵称对应的用户：

```bash
weibo-spider search-user --name "人民日报" --output data/search_user.csv
```

## Python 调用

```python
from weibo_spider import WeiboClient, TopicSpider

client = WeiboClient()
spider = TopicSpider(client)
rows = list(spider.iter_search("萝卜快跑", pages=2))
```

## 输出字段

不同命令输出字段略有差异，核心字段包括：

- `wid` / `mid`：微博或互动记录 ID
- `uid` / `user_id`：用户 ID
- `screen_name` / `user_name`：用户昵称
- `publish_time`：发布时间
- `text`：正文，已尽量去除 HTML 标签
- `like_count` / `comment_count` / `forward_count`：互动数
- `image_urls` / `video_url`：媒体链接

## 项目结构

```text
src/
  weibo_spider/
    cli.py        命令行入口
    client.py     HTTP 客户端、Cookie、限速、重试
    exporters.py  CSV 导出
    models.py     数据结构
    scrapers.py   各类抓取器
    utils.py      时间、文本、ID 转换等工具
tests/
  test_utils.py 基础单元测试
```

## 当前限制

- 微博接口没有稳定公开 API，接口字段、访问限制和 Cookie 要求可能随时变化。
- 本项目不内置账号密码登录，也不绕过验证码、风控或访客墙。
- 如果看到 `requires a logged-in Weibo cookie`，请在浏览器登录微博后复制 Cookie，并降低抓取频率。
