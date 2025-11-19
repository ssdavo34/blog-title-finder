"""
네이버 블로그 크롤러
"""
from typing import List, Optional
from datetime import datetime
import feedparser
import requests
from bs4 import BeautifulSoup
import re

from .base import BaseCrawler
from ..core.models import Post
from ..utils.log import logger
from ..utils.date_utils import parse_date, is_within_range


class NaverCrawler(BaseCrawler):
    """네이버 블로그 크롤러"""

    def __init__(self, config):
        super().__init__(config)
        # URL에서 블로그 ID 추출
        self.blog_id = self._extract_blog_id()

    def _extract_blog_id(self) -> str:
        """URL에서 네이버 블로그 ID 추출"""
        # https://blog.naver.com/아이디 형식
        match = re.search(r'blog\.naver\.com/([^/\?]+)', self.url)
        if match:
            return match.group(1)
        return ''

    def fetch_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        네이버 블로그에서 게시글 목록을 가져옴
        우선 RSS를 시도하고, 실패 시 HTML 파싱 시도

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜

        Returns:
            Post 객체 리스트
        """
        if not self.blog_id:
            logger.error(f"[{self.blog_name}] Failed to extract blog ID from URL: {self.url}")
            return []

        posts = []

        # 1. RSS 시도
        try:
            posts = self._fetch_from_rss(start_date, end_date)
            if posts:
                logger.info(f"[{self.blog_name}] Fetched {len(posts)} posts from RSS")
                return posts
        except Exception as e:
            logger.warning(f"[{self.blog_name}] RSS fetch failed: {e}")

        # 2. HTML 파싱 시도 (모바일 페이지)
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
        rss_url = f"https://rss.blog.naver.com/{self.blog_id}.xml"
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
                if 'description' in entry:
                    from html import unescape
                    desc = unescape(entry.description)
                    desc = re.sub(r'<[^>]+>', '', desc).strip()
                    extra['summary'] = desc[:200]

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

    def _fetch_from_html(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        HTML 파싱으로 게시글 가져오기
        모바일 페이지를 사용 (PC 페이지는 iframe으로 복잡함)
        """
        # 모바일 페이지 URL
        mobile_url = f"https://m.blog.naver.com/PostList.naver?blogId={self.blog_id}"
        logger.debug(f"Fetching HTML from: {mobile_url}")

        headers = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1'
        }

        self._sleep()
        response = requests.get(mobile_url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')
        posts = []

        # 모바일 페이지의 글 목록 파싱
        # 구조: <div class="post_item">
        post_items = soup.find_all('div', class_='post_item')

        if not post_items:
            # 다른 클래스 시도
            post_items = soup.find_all(['li', 'div'], class_=lambda x: x and 'list' in str(x).lower())

        for item in post_items[:50]:  # 최대 50개
            try:
                # 제목과 링크
                title_elem = item.find('a', class_=lambda x: x and 'title' in str(x).lower())
                if not title_elem:
                    title_elem = item.find('a')

                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                url = title_elem.get('href', '')

                if not title or not url:
                    continue

                # 상대 URL을 절대 URL로 변환
                if url.startswith('/'):
                    url = 'https://m.blog.naver.com' + url
                elif not url.startswith('http'):
                    url = f"https://blog.naver.com/{self.blog_id}/{url}"

                # 날짜 찾기
                date_elem = item.find(['span', 'div'], class_=lambda x: x and 'date' in str(x).lower())
                if not date_elem:
                    date_elem = item.find('span', class_='se_publishDate')

                published_at = None
                if date_elem:
                    date_str = date_elem.get_text(strip=True)
                    published_at = parse_date(date_str)

                # 날짜를 찾을 수 없으면 현재 시각 사용
                if not published_at:
                    published_at = datetime.now()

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
                logger.warning(f"Failed to parse HTML item: {e}")
                continue

        return posts

    def _fetch_with_api(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Post]:
        """
        네이버 블로그 API를 사용한 게시글 가져오기
        (선택적 확장 기능 - API 키 필요)

        네이버 개발자 센터에서 API 키를 발급받아 사용할 수 있습니다.
        """
        api_key = self.config.extra_config.get('naver_api_key')
        api_secret = self.config.extra_config.get('naver_api_secret')

        if not api_key or not api_secret:
            raise Exception("Naver API credentials not configured")

        # API 구현은 필요시 추가
        # https://developers.naver.com/docs/serviceapi/search/blog/blog.md
        raise NotImplementedError("Naver API integration not yet implemented")
