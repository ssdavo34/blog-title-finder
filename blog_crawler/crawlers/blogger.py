"""
구글 블로그스팟(Blogger) 크롤러
"""
from typing import List, Optional
from datetime import datetime
import feedparser
import requests

from .base import BaseCrawler
from ..core.models import Post
from ..utils.log import logger
from ..utils.date_utils import parse_date, is_within_range


class BloggerCrawler(BaseCrawler):
    """구글 블로그스팟(Blogger) 크롤러"""

    def fetch_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        블로그스팟에서 게시글 목록을 가져옴
        Atom/RSS 피드 사용

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜

        Returns:
            Post 객체 리스트
        """
        posts = []

        # Atom 피드 시도
        try:
            posts = self._fetch_from_feed(start_date, end_date, feed_type='atom')
            if posts:
                logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from Atom feed")
                return posts
        except Exception as e:
            logger.warning(f"[{self.blog_name}] Atom feed fetch failed: {e}")

        # RSS 피드 시도 (fallback)
        try:
            posts = self._fetch_from_feed(start_date, end_date, feed_type='rss')
            logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from RSS feed")
            return posts
        except Exception as e:
            logger.error(f"[{self.blog_name}] RSS feed fetch failed: {e}")

        return posts

    def _fetch_from_feed(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        feed_type: str = 'atom'
    ) -> List[Post]:
        """
        피드에서 게시글 가져오기

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜
            feed_type: 'atom' 또는 'rss'
        """
        # 블로그스팟 피드 URL 패턴
        base_url = self.url.rstrip('/')

        if feed_type == 'atom':
            feed_urls = [
                f"{base_url}/feeds/posts/default",
                f"{base_url}/atom.xml",
            ]
        else:
            feed_urls = [
                f"{base_url}/feeds/posts/default?alt=rss",
                f"{base_url}/rss.xml",
            ]

        # 파라미터: 최대 게시글 수
        max_results = 100

        feed = None
        for feed_url in feed_urls:
            try:
                full_url = f"{feed_url}?max-results={max_results}" if '?' not in feed_url else f"{feed_url}&max-results={max_results}"
                logger.debug(f"Fetching feed from: {full_url}")
                feed = feedparser.parse(full_url)
                if feed.entries:
                    break
            except Exception as e:
                logger.debug(f"Failed to fetch {feed_url}: {e}")
                continue

        if not feed or not feed.entries:
            raise Exception(f"No {feed_type} entries found")

        posts = []
        for entry in feed.entries:
            try:
                # 제목
                title = entry.get('title', '').strip()
                if not title:
                    continue

                # URL
                url = entry.get('link', '').strip()
                if not url:
                    # 블로그스팟은 때때로 'links' 배열에 있음
                    if 'links' in entry:
                        for link in entry.links:
                            if link.get('rel') == 'alternate':
                                url = link.get('href', '').strip()
                                break

                if not url:
                    continue

                # 발행일
                published_str = entry.get('published', '') or entry.get('updated', '')
                published_at = parse_date(published_str)
                if not published_at:
                    logger.warning(f"Failed to parse date: {published_str}")
                    continue

                # 날짜 필터링
                if start_date and end_date:
                    if not is_within_range(published_at, start_date, end_date):
                        continue

                # 추가 정보
                extra = {}

                # 카테고리/태그
                if 'tags' in entry:
                    extra['tags'] = [tag.term for tag in entry.tags]

                # 요약
                if 'summary' in entry:
                    from html import unescape
                    import re
                    summary = unescape(entry.summary)
                    summary = re.sub(r'<[^>]+>', '', summary).strip()
                    extra['summary'] = summary[:200]

                # 작성자
                if 'author' in entry:
                    extra['author'] = entry.author

                post = self._create_post(
                    title=title,
                    url=url,
                    published_at=published_at,
                    extra=extra
                )
                posts.append(post)

            except Exception as e:
                logger.warning(f"Failed to parse entry: {e}")
                continue

        return posts

    def _fetch_with_pagination(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        페이지네이션을 사용한 전체 게시글 가져오기
        (필요한 경우 확장 가능)
        """
        # 블로그스팟 API는 start-index와 max-results 파라미터로 페이지네이션 지원
        # 기본 구현은 한 번에 최대 100개까지만 가져오도록 제한
        return self._fetch_from_feed(start_date, end_date)
