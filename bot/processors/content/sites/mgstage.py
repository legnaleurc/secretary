from pathlib import PurePath
from urllib.parse import SplitResult

from bot.context import Context
from bot.lib.answer import make_av_answer
from bot.types.answer import Answer


async def solve(
    *, url: str, parsed_url: SplitResult, context: Context
) -> Answer | None:
    if parsed_url.hostname != "www.mgstage.com":
        return None

    path = PurePath(parsed_url.path)
    if path.parts[1] != "product":
        return None
    if path.parts[2] != "product_detail":
        return None

    av_id = path.parts[3]

    return make_av_answer(av_id, url=url, dvd_origin=context.dvd_origin)
