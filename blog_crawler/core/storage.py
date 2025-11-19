"""
SQLite 데이터베이스 스토리지 모듈
"""
import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import json

from .models import Post
from ..utils.log import logger


class Storage:
    """SQLite 기반 게시글 저장소"""

    def __init__(self, db_path: str = 'blog_crawler/blog_posts.db'):
        """
        Args:
            db_path: 데이터베이스 파일 경로
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self._init_db()

    def _init_db(self):
        """데이터베이스 및 테이블 초기화"""
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                blog_name TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                published_at TEXT NOT NULL,
                crawled_at TEXT NOT NULL,
                extra TEXT,
                UNIQUE(url, published_at)
            )
        ''')

        # 인덱스 생성
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_published_at
            ON posts(published_at)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_platform_blog
            ON posts(platform, blog_name)
        ''')

        self.conn.commit()
        logger.info(f"Database initialized: {self.db_path}")

    def insert_post(self, post: Post) -> bool:
        """
        게시글 저장 (중복 시 무시)

        Args:
            post: Post 객체

        Returns:
            저장 성공 여부
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO posts
                (platform, blog_name, title, url, published_at, crawled_at, extra)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                post.platform,
                post.blog_name,
                post.title,
                post.url,
                post.published_at.isoformat(),
                post.crawled_at.isoformat(),
                json.dumps(post.extra, ensure_ascii=False)
            ))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to insert post: {e}")
            return False

    def insert_posts(self, posts: List[Post]) -> int:
        """
        여러 게시글 일괄 저장

        Args:
            posts: Post 객체 리스트

        Returns:
            저장된 게시글 수
        """
        count = 0
        for post in posts:
            if self.insert_post(post):
                count += 1
        logger.info(f"Inserted {count} new posts out of {len(posts)}")
        return count

    def get_posts(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        platform: Optional[str] = None,
        blog_name: Optional[str] = None
    ) -> List[Post]:
        """
        게시글 조회

        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜
            platform: 플랫폼 필터
            blog_name: 블로그 이름 필터

        Returns:
            Post 객체 리스트
        """
        query = "SELECT * FROM posts WHERE 1=1"
        params = []

        if start_date:
            query += " AND published_at >= ?"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND published_at <= ?"
            params.append(end_date.isoformat())

        if platform:
            query += " AND platform = ?"
            params.append(platform)

        if blog_name:
            query += " AND blog_name = ?"
            params.append(blog_name)

        query += " ORDER BY published_at DESC"

        cursor = self.conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

        posts = []
        for row in rows:
            try:
                extra = json.loads(row['extra']) if row['extra'] else {}
                post = Post(
                    platform=row['platform'],
                    blog_name=row['blog_name'],
                    title=row['title'],
                    url=row['url'],
                    published_at=datetime.fromisoformat(row['published_at']),
                    crawled_at=datetime.fromisoformat(row['crawled_at']),
                    extra=extra
                )
                posts.append(post)
            except Exception as e:
                logger.error(f"Failed to parse post row: {e}")
                continue

        return posts

    def get_post_count(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> int:
        """게시글 수 조회"""
        query = "SELECT COUNT(*) FROM posts WHERE 1=1"
        params = []

        if start_date:
            query += " AND published_at >= ?"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND published_at <= ?"
            params.append(end_date.isoformat())

        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()[0]

    def close(self):
        """데이터베이스 연결 종료"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
