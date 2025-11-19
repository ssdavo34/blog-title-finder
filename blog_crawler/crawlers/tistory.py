"""
티스토리 블로그 크롤러
"""
from typing import List, Optional
from datetime import datetime
import feedparser
import requests
from bs4 import BeautifulSoup

from .base import BaseCrawler
from ..core.models import Post
from ..utils.log import logger
from ..utils.date_utils import parse_date, is_within_range


class TistoryCrawler(BaseCrawler):
    """티스토리 블로그 크롤러"""

    def fetch_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        티스토리 블로그에서 게시글 목록을 가져옴
        우선 RSS를 시도하고, 실패 시 HTML 파싱 시도

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜

        Returns:
            Post 객체 리스트
        """
        posts = []

        # 1. RSS 시도
        try:
            posts = self._fetch_from_rss(start_date, end_date)
            if posts:
                logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from RSS")
                return posts
        except Exception as e:
            logger.warning(f"[{self.blog_name}] RSS fetch failed: {e}")

        # 2. HTML 파싱 시도 (fallback)
        try:
            posts = self._fetch_from_html(start_date, end_date)
            logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from HTML")
            return posts
        except Exception as e:
            logger.error(f"[{self.blog_name}] HTML fetch failed: {e}")

        return posts

    def _fetch_from_rss(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """RSS 피드에서 게시글 가져오기"""
        rss_url = f"{self.url.rstrip('/')}/rss"
        logger.debug(f"Fetching RSS from: {rss_url}")

        feed = feedparser.parse(rss_url)

        if not feed.entries:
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
                published_str = entry.get('published', '')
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
                if 'tags' in entry:
                    extra['tags'] = [tag.term for tag in entry.tags]
                if 'summary' in entry:
                    extra['summary'] = entry.summary[:200]  # 요약 (최대 200자)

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

    def _fetch_from_html(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """HTML 페이지에서 게시글 가져오기 (fallback)"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(self.url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')
        posts = []

        # 티스토리 기본 스킨의 글 목록 구조 파싱
        # 일반적인 구조: <article> 또는 <div class="article"> 태그
        articles = soup.find_all(['article', 'div'], class_=lambda x: x and 'article' in str(x).lower())

        for article in articles[:20]:  # 최대 20개까지만
            try:
                # 제목과 링크 찾기
                title_elem = article.find(['h2', 'h3', 'a'], class_=lambda x: x and 'title' in str(x).lower())
                if not title_elem:
                    title_elem = article.find('a')

                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                url = title_elem.get('href', '')

                if not title or not url:
                    continue

                # 상대 URL을 절대 URL로 변환
                if url.startswith('/'):
                    url = self.url.rstrip('/') + url

                # 날짜 찾기
                date_elem = article.find(['time', 'span'], class_=lambda x: x and 'date' in str(x).lower())
                if date_elem:
                    date_str = date_elem.get('datetime') or date_elem.get_text(strip=True)
                    published_at = parse_date(date_str)
                else:
                    # 날짜를 찾을 수 없으면 현재 시각 사용
                    published_at = datetime.now()

                if not published_at:
                    continue

                # 날짜 필터링
                if start_date and end_date:
                    if not is_within_range(published_at, start_date, end_date):
                        continue

                post = self._create_post(
                    title=title,
                    url=url,
                    published_at=published_at
                )
                posts.append(post)

            except Exception as e:
                logger.warning(f"Failed to parse article: {e}")
                continue

        return posts
