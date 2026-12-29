import re
from collections.abc import Iterable
from logging import getLogger
from pathlib import PurePath
from urllib.parse import SplitResult, parse_qs

from bs4 import BeautifulSoup

from bot.context import Context
from bot.lib.answer import make_av_answer, make_book_answer
from bot.lib.fetch.aio import get_html, get_json
from bot.types.answer import Answer


_L = getLogger(__name__)
_VIDEO_CATEGORIES: set[tuple[str, str]] = {
    ("digital", "videoa"),
    ("digital", "videoc"),
    ("mono", "dvd"),
}
_DOUJIN_CATEGORIES: set[tuple[str, str]] = {
    ("dc", "doujin"),
}
_BOOK_CATEGORIES: set[tuple[str, str]] = {
    ("mono", "book"),
}


async def solve(
    *, url: str, parsed_url: SplitResult, context: Context
) -> Answer | None:
    av_id = (
        _find_av_id(url=url, parsed_url=parsed_url)
        or _find_av_id_in_video(url=url, parsed_url=parsed_url)
        or _find_av_id_in_tv(url=url, parsed_url=parsed_url)
    )
    if av_id:
        return make_av_answer(av_id, url=url, dvd_origin=context.dvd_origin)

    author, is_ai = await _find_doujin_author(url=url, parsed_url=parsed_url)
    if author:
        return make_book_answer(
            author, url=url, dvd_origin=context.dvd_origin, should_delete=is_ai
        )

    author = await _find_book_author_from_www(
        url=url, parsed_url=parsed_url
    ) or await _find_book_author_from_book(url=url, parsed_url=parsed_url)
    if author:
        return make_book_answer(author, url=url, dvd_origin=context.dvd_origin)

    return None


def _find_av_id(*, url: str, parsed_url: SplitResult) -> str:
    if parsed_url.hostname != "www.dmm.co.jp":
        return ""

    path = PurePath(parsed_url.path)
    category = (path.parts[1], path.parts[2])
    if category not in _VIDEO_CATEGORIES:
        return ""

    return _find_id_from_path(path.parts)


def _find_av_id_in_video(*, url: str, parsed_url: SplitResult) -> str:
    if parsed_url.hostname != "video.dmm.co.jp":
        return ""

    queries = parse_qs(parsed_url.query)
    last = queries.get("id", [""])[-1]
    return _parse_av_id(last)


def _find_av_id_in_tv(*, url: str, parsed_url: SplitResult) -> str:
    if parsed_url.hostname != "tv.dmm.co.jp":
        return ""

    queries = parse_qs(parsed_url.query)
    last = queries.get("content", [""])[-1]
    return _parse_av_id(last)


async def _find_doujin_author(*, url: str, parsed_url: SplitResult) -> tuple[str, bool]:
    if parsed_url.hostname != "www.dmm.co.jp":
        return "", False

    path = PurePath(parsed_url.path)
    category = (path.parts[1], path.parts[2])
    if category not in _DOUJIN_CATEGORIES:
        return "", False

    html = await _get_dmm_html(url)
    if html is None:
        return "", False

    anchor = html.select_one(".circleName__txt")
    if not anchor:
        return "", False
    author = anchor.text.strip()

    genre = html.select_one(".c_icon_productGenre")
    if not genre:
        return author, False

    is_ai = "AI" in genre.text

    return author, is_ai


async def _find_book_author_from_www(*, url: str, parsed_url: SplitResult) -> str:
    if parsed_url.hostname != "www.dmm.co.jp":
        return ""

    path = PurePath(parsed_url.path)
    category = (path.parts[1], path.parts[2])
    if category not in _BOOK_CATEGORIES:
        return ""

    html = await _get_dmm_html(url)
    if html is None:
        return ""

    selector = "table.mg-b20 > tr:nth-child(2) > td:nth-child(2) > a:nth-child(1)"
    anchor = html.select_one(selector)
    if not anchor:
        return ""
    author = anchor.text.strip()

    return author


async def _find_book_author_from_book(*, url: str, parsed_url: SplitResult) -> str:
    if parsed_url.hostname != "book.dmm.co.jp":
        return ""

    path = PurePath(parsed_url.path)
    if path.parts[1] != "product":
        return ""

    book_id = path.parts[3]

    try:
        data = await get_json(
            "https://book.dmm.co.jp/ajax/bff/content/",
            queries={
                "shop_name": "adult",
                "content_id": book_id,
            },
        )
    except Exception:
        _L.exception("failed to fetch dmm book id=%s", book_id)
        return ""

    name_list: list[str] = [_["name"] for _ in data["author"]]
    name_list = [_ for _ in name_list if not _.endswith("編集部")]
    name = " ".join(name_list)
    return name


async def _get_dmm_html(url: str) -> BeautifulSoup | None:
    try:
        return await get_html(url, cookies={"age_check_done": "1"})
    except Exception:
        _L.exception("failed to fetch dmm url=%s", url)
        return None


def _find_id_from_path(args: Iterable[str]) -> str:
    av_id = ""
    for arg in args:
        rv = re.match(r"^cid=(.+)$", arg)
        if not rv:
            continue
        av_id = rv.group(1)
        break
    else:
        return ""

    return _parse_av_id(av_id)


def _parse_av_id(raw_code: str) -> str:
    raw_code = _strip_prefix(raw_code)
    raw_code = _strip_postfix(raw_code)
    rv = re.search(r"\d*([a-z]+)0*(\d+)", raw_code)
    if not rv:
        return ""

    major = rv.group(1).upper()
    minor = rv.group(2)
    return f"{major}-{minor.zfill(3)}"


def _strip_prefix(raw_code: str) -> str:
    # BD, 特典
    if raw_code.startswith("k9"):
        return raw_code[2:]
    # DVD, 生写真3枚付き
    if raw_code.startswith("tk"):
        return raw_code[2:]
    # DVD, rental
    if raw_code.startswith("4"):
        return raw_code[1:]
    # BD
    if raw_code.startswith("9"):
        return raw_code[1:]
    return raw_code


def _strip_postfix(raw_code: str) -> str:
    if raw_code.endswith("bod"):
        return raw_code[:-3]
    return raw_code
