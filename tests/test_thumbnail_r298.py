"""R298 回归：Calibre 的 aware UTC 时间必须能与 app.db 的 naive UTC 时间比较。"""
from datetime import datetime, timezone

from cps.tasks.thumbnail import _is_newer


def test_aware_book_timestamp_is_not_newer_than_later_naive_thumbnail():
    # 生产实测：book.last_modified 带 UTC tzinfo，thumbnail.generated_at 从 app.db 读回无 tzinfo。
    book_last_modified = datetime(2026, 8, 29, 1, 43, 34, 77218, tzinfo=timezone.utc)
    generated_at = datetime(2026, 11, 8, 1, 37, 47, 576974)

    assert _is_newer(book_last_modified, generated_at) is False


def test_newer_aware_book_timestamp_refreshes_old_naive_thumbnail():
    book_last_modified = datetime(2026, 12, 1, 2, 3, 4, tzinfo=timezone.utc)
    generated_at = datetime(2026, 11, 8, 1, 37, 47, 576974)

    assert _is_newer(book_last_modified, generated_at) is True


def test_naive_book_timestamp_is_interpreted_as_utc():
    book_last_modified = datetime(2026, 12, 1, 2, 3, 4)
    generated_at = datetime(2026, 11, 8, 1, 37, 47, 576974)

    assert _is_newer(book_last_modified, generated_at) is True
