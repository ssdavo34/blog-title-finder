"""
크롤러 베이스 클래스
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime
import time

from ..core.models import Post, BlogConfig
from ..utils.log import logger


class BaseCrawler(ABC):
    """모든 크롤러의 베이스 클래스"""

    def __init__(self, config: BlogConfig):
        """
        Args:
            config: 블로그 설정 객체
        """
        self.config = config
        self.platform = config.platform
        self.blog_name = config.name
        self.url = config.url
        self.delay = config.extra_config.get('delay', 1)  # 요청 간 딜레이 (초)

    @abstractmethod
    def fetch_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        게시글 목록을 가져옴

        Args:
            start_date: 시작 날짜 (이 날짜 이후 게시글)
            end_date: 종료 날짜 (이 날짜 이전 게시글)

        Returns:
            Post 객체 리스트
        """
        pass

    def _sleep(self):
        """요청 간 딜레이"""
        if self.delay > 0:
            time.sleep(self.delay)

    def _create_post(
        self,
        title: str,
        url: str,
        published_at: datetime,
        extra: dict = None
    ) -> Post:
        """Post 객체 생성 헬퍼 메서드"""
        return Post(
            platform=self.platform,
            blog_name=self.blog_name,
            title=title,
            url=url,
            published_at=published_at,
            extra=extra or {}
        )

    def validate_config(self) -> bool:
        """설정 유효성 검증"""
        return self.config.validate()

    def __repr__(self):
        return f"<{self.__class__.__name__}(blog_name='{self.blog_name}', url='{self.url}')>"
