from bot.lib.keyboard import make_av_keyboard, make_book_keyboard, make_link_preview
from bot.types.answer import Answer


def make_av_answer(av_id: str, *, url: str, dvd_origin: str) -> Answer:
    return Answer(
        text=av_id,
        keyboard=make_av_keyboard(av_id, dvd_origin=dvd_origin),
        link_preview=make_link_preview(url),
    )


def make_book_answer(
    author: str, *, url: str, dvd_origin: str, should_delete: bool = False
) -> Answer:
    return Answer(
        text=author,
        should_delete=should_delete,
        keyboard=make_book_keyboard(author, dvd_origin=dvd_origin),
        link_preview=make_link_preview(url),
    )
