from urllib.parse import SplitResult

from bot.context import Context
from bot.processors.content.nh import solve_gallery
from bot.types.answer import Answer


async def solve(
    *, url: str, parsed_url: SplitResult, context: Context
) -> Answer | None:
    if parsed_url.hostname != "nhentai.net":
        return None

    if not parsed_url.path.startswith("/g/"):
        return None

    return await solve_gallery(url, dvd_origin=context.dvd_origin)
