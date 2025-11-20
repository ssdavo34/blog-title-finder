#!/usr/bin/env python3
"""
블로그 크롤러 메인 실행 파일
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime
import yaml

from core.models import BlogConfig
from core.storage import Storage
from core.exporter import ExcelExporter
from crawlers.tistory import TistoryCrawler
from crawlers.wordpress import WordPressCrawler
from crawlers.blogger import BloggerCrawler
from crawlers.naver import NaverCrawler
from utils.log import setup_logger
from utils.date_utils import get_date_range, parse_date, to_kst

logger = setup_logger()


class BlogCrawlerApp:
    """블로그 크롤러 애플리케이션"""

    CRAWLER_MAP = {
        'tistory': TistoryCrawler,
        'wordpress': WordPressCrawler,
        'blogger': BloggerCrawler,
        'naver': NaverCrawler,
    }

    def __init__(self, config_path: str = 'blog_crawler/config/blogs.yaml'):
        """
        Args:
            config_path: 설정 파일 경로
        """
        self.config_path = Path(config_path)
        self.blog_configs = []
        self.storage = Storage()
        self.exporter = ExcelExporter()

    def load_config(self):
        """설정 파일 로드"""
        if not self.config_path.exists():
            logger.error(f"Config file not found: {self.config_path}")
            logger.info("Creating example config file...")
            self._create_example_config()
            logger.info(f"Please edit the config file: {self.config_path}")
            sys.exit(1)

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data or 'blogs' not in data:
                logger.error("Invalid config file format")
                sys.exit(1)

            for blog_data in data['blogs']:
                config = BlogConfig(
                    name=blog_data['name'],
                    platform=blog_data['platform'],
                    url=blog_data['url'],
                    active=blog_data.get('active', True),
                    extra_config=blog_data.get('extra_config', {})
                )

                if config.validate():
                    if config.active:
                        self.blog_configs.append(config)
                else:
                    logger.warning(f"Invalid blog config: {config.name}")

            logger.info(f"Loaded {len(self.blog_configs)} blog configurations")

        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            sys.exit(1)

    def _create_example_config(self):
        """예제 설정 파일 생성"""
        example_config = {
            'blogs': [
                {
                    'name': '내 티스토리 블로그',
                    'platform': 'tistory',
                    'url': 'https://example.tistory.com',
                    'active': True,
                    'extra_config': {
                        'delay': 1
                    }
                },
                {
                    'name': '워드프레스 블로그',
                    'platform': 'wordpress',
                    'url': 'https://example.com',
                    'active': True,
                    'extra_config': {
                        'delay': 1
                    }
                },
                {
                    'name': '네이버 블로그',
                    'platform': 'naver',
                    'url': 'https://blog.naver.com/example',
                    'active': True,
                    'extra_config': {
                        'delay': 2
                    }
                },
                {
                    'name': '블로그스팟',
                    'platform': 'blogger',
                    'url': 'https://example.blogspot.com',
                    'active': True,
                    'extra_config': {
                        'delay': 1
                    }
                }
            ]
        }

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(example_config, f, allow_unicode=True, default_flow_style=False)

    def crawl_all(
        self,
        days: int = None,
        start_date: datetime = None,
        end_date: datetime = None,
        crawl_all: bool = False,
        export_excel: bool = True,
        export_csv: bool = False
    ):
        """
        모든 블로그 크롤링 실행

        Args:
            days: 최근 며칠 치 게시글을 가져올지
            start_date: 시작 날짜 (YYYY-MM-DD 형식)
            end_date: 종료 날짜 (YYYY-MM-DD 형식)
            crawl_all: 전체 크롤링 (날짜 제한 없음)
            export_excel: 엑셀 파일로 내보내기
            export_csv: CSV 파일로 내보내기
        """
        # 날짜 범위 결정
        if crawl_all:
            # 전체 크롤링
            start_date, end_date = None, None
            logger.info("Crawling ALL posts (no date limit)")
        elif start_date and end_date:
            # 커스텀 기간
            logger.info(f"Crawling posts from {start_date.date()} to {end_date.date()}")
        elif days:
            # 최근 N일
            start_date, end_date = get_date_range(days)
            logger.info(f"Crawling posts from {start_date.date()} to {end_date.date()}")
        else:
            # 기본값: 최근 7일
            start_date, end_date = get_date_range(7)
            logger.info(f"Crawling posts from {start_date.date()} to {end_date.date()}")

        all_posts = []
        success_count = 0
        fail_count = 0

        for config in self.blog_configs:
            try:
                logger.info(f"Crawling: {config.name} ({config.platform})")

                # 크롤러 생성
                crawler_class = self.CRAWLER_MAP.get(config.platform)
                if not crawler_class:
                    logger.error(f"Unsupported platform: {config.platform}")
                    fail_count += 1
                    continue

                crawler = crawler_class(config)

                # 게시글 가져오기
                posts = crawler.fetch_posts(start_date, end_date)

                if posts:
                    logger.info(f"✓ Found {len(posts)} posts from {config.name}")
                    all_posts.extend(posts)
                    success_count += 1
                else:
                    logger.warning(f"✗ No posts found from {config.name}")
                    fail_count += 1

            except Exception as e:
                logger.error(f"✗ Failed to crawl {config.name}: {e}")
                fail_count += 1

        # 데이터베이스에 저장
        if all_posts:
            new_count = self.storage.insert_posts(all_posts)
            logger.info(f"Saved {new_count} new posts to database")

            # 엑셀 내보내기
            if export_excel:
                try:
                    excel_path = self.exporter.export_posts(all_posts)
                    logger.info(f"✓ Excel file created: {excel_path}")
                except Exception as e:
                    logger.error(f"✗ Failed to export Excel: {e}")

            # CSV 내보내기
            if export_csv:
                try:
                    csv_path = self.exporter.export_to_csv(all_posts)
                    logger.info(f"✓ CSV file created: {csv_path}")
                except Exception as e:
                    logger.error(f"✗ Failed to export CSV: {e}")
        else:
            logger.warning("No posts to save")

        # 요약
        logger.info(f"\n{'='*60}")
        logger.info(f"Crawling Summary:")
        logger.info(f"  Total blogs: {len(self.blog_configs)}")
        logger.info(f"  Success: {success_count}")
        logger.info(f"  Failed: {fail_count}")
        logger.info(f"  Total posts found: {len(all_posts)}")
        logger.info(f"{'='*60}")

    def query_posts(
        self,
        days: int = None,
        start_date: datetime = None,
        end_date: datetime = None,
        query_all: bool = False,
        export_excel: bool = True
    ):
        """
        데이터베이스에서 게시글 조회 및 내보내기

        Args:
            days: 최근 며칠 치 게시글 조회
            start_date: 시작 날짜
            end_date: 종료 날짜
            query_all: 전체 조회 (날짜 제한 없음)
            export_excel: 엑셀 파일로 내보내기
        """
        # 날짜 범위 결정
        if query_all:
            start_date, end_date = None, None
            logger.info("Querying ALL posts from database")
        elif start_date and end_date:
            logger.info(f"Querying posts from {start_date.date()} to {end_date.date()}")
        elif days:
            start_date, end_date = get_date_range(days)
            logger.info(f"Querying posts from {start_date.date()} to {end_date.date()}")
        else:
            start_date, end_date = get_date_range(30)
            logger.info(f"Querying posts from {start_date.date()} to {end_date.date()}")

        posts = self.storage.get_posts(start_date, end_date)

        logger.info(f"Found {len(posts)} posts in database")

        if posts and export_excel:
            excel_path = self.exporter.export_posts(posts)
            logger.info(f"Excel file created: {excel_path}")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description='블로그 제목 & 발행일 크롤러',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  # 최근 7일 게시글 크롤링
  python -m blog_crawler.main --days 7

  # 전체 크롤링 (모든 게시글)
  python -m blog_crawler.main --all

  # 특정 기간 크롤링
  python -m blog_crawler.main --start-date 2023-01-01 --end-date 2023-12-31

  # 최근 30일 크롤링 (CSV로도 내보내기)
  python -m blog_crawler.main --days 30 --csv

  # 데이터베이스에서 전체 조회 후 엑셀 생성
  python -m blog_crawler.main --query --all

  # 설정 파일 지정
  python -m blog_crawler.main --config my_blogs.yaml --days 7
        """
    )

    parser.add_argument(
        '--config',
        default='blog_crawler/config/blogs.yaml',
        help='설정 파일 경로 (기본값: blog_crawler/config/blogs.yaml)'
    )

    parser.add_argument(
        '--days',
        type=int,
        default=None,
        help='최근 며칠 치 게시글을 가져올지 (기본값: 7일)'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        dest='crawl_all',
        help='전체 크롤링 (날짜 제한 없이 모든 게시글)'
    )

    parser.add_argument(
        '--start-date',
        type=str,
        help='시작 날짜 (YYYY-MM-DD 형식, 예: 2023-01-01)'
    )

    parser.add_argument(
        '--end-date',
        type=str,
        help='종료 날짜 (YYYY-MM-DD 형식, 예: 2023-12-31)'
    )

    parser.add_argument(
        '--csv',
        action='store_true',
        help='CSV 파일로도 내보내기'
    )

    parser.add_argument(
        '--no-excel',
        action='store_true',
        help='엑셀 파일 생성하지 않기'
    )

    parser.add_argument(
        '--query',
        action='store_true',
        help='크롤링 대신 데이터베이스에서 조회만 하기'
    )

    args = parser.parse_args()

    # 날짜 파싱
    start_date = None
    end_date = None

    if args.start_date:
        try:
            start_date = parse_date(args.start_date)
            if not start_date:
                logger.error(f"Invalid start date format: {args.start_date}")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Failed to parse start date: {e}")
            sys.exit(1)

    if args.end_date:
        try:
            end_date = parse_date(args.end_date)
            if not end_date:
                logger.error(f"Invalid end date format: {args.end_date}")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Failed to parse end date: {e}")
            sys.exit(1)

    # 날짜 검증
    if (args.start_date and not args.end_date) or (args.end_date and not args.start_date):
        logger.error("Both --start-date and --end-date must be provided together")
        sys.exit(1)

    if start_date and end_date and start_date > end_date:
        logger.error("Start date must be before end date")
        sys.exit(1)

    # 애플리케이션 실행
    app = BlogCrawlerApp(config_path=args.config)
    app.load_config()

    if args.query:
        # 조회 모드
        app.query_posts(
            days=args.days,
            start_date=start_date,
            end_date=end_date,
            query_all=args.crawl_all,
            export_excel=not args.no_excel
        )
    else:
        # 크롤링 모드
        app.crawl_all(
            days=args.days,
            start_date=start_date,
            end_date=end_date,
            crawl_all=args.crawl_all,
            export_excel=not args.no_excel,
            export_csv=args.csv
        )


if __name__ == '__main__':
    main()
