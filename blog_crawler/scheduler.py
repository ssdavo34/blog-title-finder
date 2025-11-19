#!/usr/bin/env python3
"""
블로그 크롤러 스케줄러
주기적으로 크롤링을 실행하는 스케줄러 (선택적 기능)
"""
import schedule
import time
from datetime import datetime
from main import BlogCrawlerApp
from utils.log import setup_logger

logger = setup_logger()


def run_crawler(days: int = 1):
    """크롤러 실행"""
    try:
        logger.info(f"[Scheduler] Starting scheduled crawl at {datetime.now()}")
        app = BlogCrawlerApp()
        app.load_config()
        app.crawl_all(days=days, export_excel=True, export_csv=False)
        logger.info(f"[Scheduler] Crawl completed at {datetime.now()}")
    except Exception as e:
        logger.error(f"[Scheduler] Crawl failed: {e}")


def main():
    """
    스케줄러 메인 함수

    사용 예시:
    - 매일 새벽 3시에 최근 1일 치 크롤링
    """
    logger.info("Blog Crawler Scheduler started")

    # 매일 새벽 3시에 실행
    schedule.every().day.at("03:00").do(run_crawler, days=1)

    # 대안: 매 6시간마다 실행
    # schedule.every(6).hours.do(run_crawler, days=1)

    # 대안: 매주 월요일 오전 9시에 최근 7일치 크롤링
    # schedule.every().monday.at("09:00").do(run_crawler, days=7)

    logger.info("Schedule configured:")
    for job in schedule.get_jobs():
        logger.info(f"  - {job}")

    # 스케줄 실행 루프
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # 1분마다 체크
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            break
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
            time.sleep(60)


if __name__ == '__main__':
    main()
