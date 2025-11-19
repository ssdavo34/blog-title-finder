"""
워드프레스 블로그 크롤러
"""
from typing import List, Optional
from datetime import datetime
import feedparser
import requests

from .base import BaseCrawler
from ..core.models import Post
from ..utils.log import logger
from ..utils.date_utils import parse_date, is_within_range


class WordPressCrawler(BaseCrawler):
    """워드프레스 블로그 크롤러"""

    def fetch_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        워드프레스 블로그에서 게시글 목록을 가져옴
        우선 REST API를 시도하고, 실패 시 RSS 시도

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜

        Returns:
            Post 객체 리스트
        """
        posts = []

        # 1. WordPress REST API 시도
        try:
            posts = self._fetch_from_api(start_date, end_date)
            if posts:
                logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from REST API")
                return posts
        except Exception as e:
            logger.warning(f"[{self.blog_name}] REST API fetch failed: {e}")

        # 2. RSS 시도 (fallback)
        try:
            posts = self._fetch_from_rss(start_date, end_date)
            logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from RSS")
            return posts
        except Exception as e:
            logger.error(f"[{self.blog_name}] RSS fetch failed: {e}")

        return posts

    def _fetch_from_api(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """WordPress REST API에서 게시글 가져오기"""
        api_url = f"{self.url.rstrip('/')}/wp-json/wp/v2/posts"

        params = {
            'per_page': 100,  # 최대 100개
            'orderby': 'date',
            'order': 'desc'
        }

        # 날짜 필터링 (API 지원)
        if start_date:
            params['after'] = start_date.isoformat()
        if end_date:
            params['before'] = end_date.isoformat()

        logger.debug(f"Fetching from API: {api_url}")

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(api_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list):
            raise Exception("Invalid API response format")

        posts = []
        for item in data:
            try:
                # 제목
                title = item.get('title', {}).get('rendered', '').strip()
                if not title:
                    continue

                # HTML 태그 제거
                from html import unescape
                import re
                title = unescape(title)
                title = re.sub(r'<[^>]+>', '', title)

                # URL
                url = item.get('link', '').strip()
                if not url:
                    continue

                # 발행일
                date_str = item.get('date_gmt', '') or item.get('date', '')
                published_at = parse_date(date_str)
                if not published_at:
                    continue

                # 추가 정보
                extra = {}

                # 카테고리 (ID만 있음, 이름을 가져오려면 추가 API 호출 필요)
                if 'categories' in item:
                    extra['category_ids'] = item['categories']

                # 태그 (ID만 있음)
                if 'tags' in item:
                    extra['tag_ids'] = item['tags']

                # 요약
                if 'excerpt' in item:
                    excerpt = item['excerpt'].get('rendered', '')
                    excerpt = unescape(excerpt)
                    excerpt = re.sub(r'<[^>]+>', '', excerpt).strip()
                    extra['summary'] = excerpt[:200]

                post = self._create_post(
                    title=title,
                    url=url,
                    published_at=published_at,
                    extra=extra
                )
                posts.append(post)

            except Exception as e:
                logger.warning(f"Failed to parse API item: {e}")
                continue

        return posts

    def _fetch_from_rss(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """RSS 피드에서 게시글 가져오기"""
        # 워드프레스는 여러 RSS URL 지원
        rss_urls = [
            f"{self.url.rstrip('/')}/feed",
            f"{self.url.rstrip('/')}/feed/",
            f"{self.url.rstrip('/')}/?feed=rss2",
        ]

        feed = None
        for rss_url in rss_urls:
            try:
                logger.debug(f"Trying RSS: {rss_url}")
                feed = feedparser.parse(rss_url)
                if feed.entries:
                    break
            except:
                continue

        if not feed or not feed.entries:
            raise Exception("No RSS entries found")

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
                    continue

                # 발행일
                published_str = entry.get('published', '') or entry.get('updated', '')
                published_at = parse_date(published_str)
                if not published_at:
                    continue

                # 날짜 필터링
                if start_date and end_date:
                    if not is_within_range(published_at, start_date, end_date):
                        continue

                # 추가 정보
                extra = {}
                if 'tags' in entry:
                    extra['tags'] = [tag.term for tag in entry.tags]
                if 'summary' in entry:
                    from html import unescape
                    import re
                    summary = unescape(entry.summary)
                    summary = re.sub(r'<[^>]+>', '', summary).strip()
                    extra['summary'] = summary[:200]

                post = self._create_post(
                    title=title,
                    url=url,
                    published_at=published_at,
                    extra=extra
                )
                posts.append(post)

            except Exception as e:
                logger.warning(f"Failed to parse RSS entry: {e}")
                continue

        return posts
