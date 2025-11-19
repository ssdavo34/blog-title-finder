"""
날짜 파싱 및 포맷 유틸리티
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Union
import re
from email.utils import parsedate_to_datetime


# KST (UTC+9)
KST = timezone(timedelta(hours=9))


def parse_date(date_str: Union[str, datetime], default_tz=KST) -> Optional[datetime]:
    """
    다양한 형식의 날짜 문자열을 파싱하여 datetime 객체로 변환

    Args:
        date_str: 날짜 문자열 또는 datetime 객체
        default_tz: 기본 타임존 (기본값: KST)

    Returns:
        datetime 객체 (KST 기준) 또는 None
    """
    if isinstance(date_str, datetime):
        return to_kst(date_str)

    if not date_str:
        return None

    try:
        # RFC 2822 형식 (RSS/Atom에서 자주 사용)
        # 예: "Wed, 15 Nov 2023 10:30:00 +0900"
        dt = parsedate_to_datetime(date_str)
        return to_kst(dt)
    except:
        pass

    # ISO 8601 형식 시도
    # 예: "2023-11-15T10:30:00+09:00", "2023-11-15T10:30:00Z"
    iso_patterns = [
        r'(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)',
        r'(\d{4}-\d{2}-\d{2})',
    ]

    for pattern in iso_patterns:
        match = re.search(pattern, date_str)
        if match:
            try:
                dt = datetime.fromisoformat(match.group(1).replace('Z', '+00:00'))
                return to_kst(dt)
            except:
                pass

    # 한국 형식 시도
    # 예: "2023.11.15", "2023년 11월 15일"
    korean_patterns = [
        (r'(\d{4})\.(\d{1,2})\.(\d{1,2})\s*(\d{1,2}):(\d{1,2}):(\d{1,2})', '%Y %m %d %H %M %S'),
        (r'(\d{4})\.(\d{1,2})\.(\d{1,2})\s*(\d{1,2}):(\d{1,2})', '%Y %m %d %H %M'),
        (r'(\d{4})\.(\d{1,2})\.(\d{1,2})', '%Y %m %d'),
        (r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일', '%Y %m %d'),
    ]

    for pattern, fmt in korean_patterns:
        match = re.search(pattern, date_str)
        if match:
            try:
                groups = match.groups()
                dt_str = ' '.join(groups)
                dt = datetime.strptime(dt_str, fmt)
                # 타임존이 없는 경우 기본 타임존 적용
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=default_tz)
                return to_kst(dt)
            except:
                pass

    return None


def to_kst(dt: datetime) -> datetime:
    """datetime 객체를 KST로 변환"""
    if dt.tzinfo is None:
        # naive datetime은 KST로 가정
        return dt.replace(tzinfo=KST)
    return dt.astimezone(KST)


def format_date(dt: datetime, fmt: str = '%Y-%m-%d %H:%M:%S') -> str:
    """datetime 객체를 지정된 형식의 문자열로 변환"""
    kst_dt = to_kst(dt)
    return kst_dt.strftime(fmt)


def get_date_range(days: int = 7) -> tuple[datetime, datetime]:
    """
    오늘부터 지정된 일수 전까지의 날짜 범위를 반환

    Args:
        days: 일수 (기본값: 7일)

    Returns:
        (시작일, 종료일) 튜플 (KST 기준)
    """
    now = datetime.now(KST)
    end_date = now
    start_date = now - timedelta(days=days)
    return start_date, end_date


def is_within_range(dt: datetime, start: datetime, end: datetime) -> bool:
    """날짜가 지정된 범위 내에 있는지 확인"""
    dt_kst = to_kst(dt)
    start_kst = to_kst(start)
    end_kst = to_kst(end)
    return start_kst <= dt_kst <= end_kst
