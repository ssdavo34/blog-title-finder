# 블로그 크롤러 (Blog Title Finder)

여러 블로그 플랫폼에서 **글 제목, URL, 발행일자**를 자동으로 수집하고 **일자별로 정리된 엑셀 파일**로 저장하는 프로그램입니다.

## 주요 기능

- **다중 플랫폼 지원**
  - 티스토리 (Tistory)
  - 워드프레스 (WordPress)
  - 네이버 블로그 (Naver Blog)
  - 구글 블로그스팟 (Blogger/Blogspot)

- **자동 크롤링**
  - RSS/Atom 피드 우선 사용
  - HTML 파싱 fallback
  - WordPress REST API 지원

- **데이터 관리**
  - SQLite 데이터베이스로 중복 제거
  - 크롤링 이력 관리

- **엑셀 리포트 생성**
  - 전체 요약 시트
  - 블로그별 시트
  - 일자별 통계 시트
  - 자동 스타일링 및 서식 적용

- **확장 가능한 구조**
  - 새로운 플랫폼 추가 용이
  - 발행 패턴 분석 등으로 확장 가능

## 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd blog-title-finder
```

### 2. Python 가상환경 생성 (권장)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. 필수 패키지 설치

```bash
pip install -r requirements.txt
```

## 설정 방법

### 1. 설정 파일 생성

```bash
cp blog_crawler/config/blogs.yaml.example blog_crawler/config/blogs.yaml
```

### 2. 블로그 정보 입력

`blog_crawler/config/blogs.yaml` 파일을 편집하여 크롤링할 블로그 정보를 입력합니다:

```yaml
blogs:
  - name: "내 티스토리 블로그"
    platform: "tistory"
    url: "https://myblog.tistory.com"
    active: true
    extra_config:
      delay: 1  # 요청 간 딜레이 (초)

  - name: "내 워드프레스 블로그"
    platform: "wordpress"
    url: "https://myblog.com"
    active: true
    extra_config:
      delay: 1
```

## 사용 방법

### 기본 사용 (최근 7일 크롤링)

```bash
python -m blog_crawler.main
```

### 기간 지정 크롤링

```bash
# 최근 30일
python -m blog_crawler.main --days 30

# 최근 1일 (어제~오늘)
python -m blog_crawler.main --days 1
```

### 전체 크롤링 (모든 게시글)

날짜 제한 없이 블로그의 모든 게시글을 크롤링:

```bash
python -m blog_crawler.main --all
```

### 커스텀 기간 크롤링

특정 시작일과 종료일을 지정하여 크롤링:

```bash
# 2023년 1월 1일부터 12월 31일까지
python -m blog_crawler.main --start-date 2023-01-01 --end-date 2023-12-31

# 2024년 6월 한 달
python -m blog_crawler.main --start-date 2024-06-01 --end-date 2024-06-30
```

### CSV 파일로도 내보내기

```bash
python -m blog_crawler.main --days 7 --csv

# 전체 크롤링 + CSV
python -m blog_crawler.main --all --csv
```

### 데이터베이스 조회 모드

크롤링 없이 이미 저장된 데이터를 엑셀로 내보내기:

```bash
# 최근 30일 조회
python -m blog_crawler.main --query --days 30

# 전체 조회
python -m blog_crawler.main --query --all

# 특정 기간 조회
python -m blog_crawler.main --query --start-date 2023-01-01 --end-date 2023-12-31
```

### 설정 파일 지정

```bash
python -m blog_crawler.main --config my_blogs.yaml --days 7
```

## 프로젝트 구조

```
blog-title-finder/
├── blog_crawler/
│   ├── config/
│   │   ├── blogs.yaml          # 블로그 설정 (실제 사용)
│   │   └── blogs.yaml.example  # 설정 예시
│   ├── crawlers/
│   │   ├── base.py            # 크롤러 베이스 클래스
│   │   ├── tistory.py         # 티스토리 크롤러
│   │   ├── wordpress.py       # 워드프레스 크롤러
│   │   ├── blogger.py         # 블로그스팟 크롤러
│   │   └── naver.py           # 네이버 블로그 크롤러
│   ├── core/
│   │   ├── models.py          # 데이터 모델
│   │   ├── storage.py         # SQLite 저장소
│   │   └── exporter.py        # 엑셀 익스포터
│   ├── utils/
│   │   ├── date_utils.py      # 날짜 유틸리티
│   │   └── log.py             # 로깅 설정
│   ├── logs/                  # 로그 파일
│   ├── output/                # 엑셀 출력 파일
│   ├── main.py               # 메인 실행 파일
│   └── blog_posts.db         # SQLite 데이터베이스
├── requirements.txt          # 필수 패키지 목록
└── README.md                # 이 파일
```

## 출력 파일

### 엑셀 파일 구조

생성된 엑셀 파일은 다음과 같은 시트를 포함합니다:

1. **전체 요약**
   - 모든 블로그의 게시글을 날짜순으로 정렬
   - 컬럼: Date, Time, Platform, BlogName, Title, URL, Category, Tags

2. **블로그별 시트**
   - 각 블로그별로 개별 시트 생성
   - 같은 구조로 해당 블로그의 게시글만 표시

3. **일자별 통계**
   - 날짜별, 플랫폼별 게시글 수
   - 피벗 테이블 형식

### 파일 위치

- 엑셀 파일: `blog_crawler/output/blog_posts_YYYYMMDD_HHMMSS.xlsx`
- 로그 파일: `blog_crawler/logs/app_YYYYMMDD.log`
- 데이터베이스: `blog_crawler/blog_posts.db`

## 자동 실행 (스케줄링)

### Windows 작업 스케줄러

1. 작업 스케줄러 열기
2. 기본 작업 만들기
3. 트리거: 매일 새벽 3시
4. 동작: 프로그램 시작
   - 프로그램: `python`
   - 인수: `-m blog_crawler.main --days 1`
   - 시작 위치: `C:\path\to\blog-title-finder`

### macOS/Linux (cron)

```bash
# crontab 편집
crontab -e

# 매일 새벽 3시 실행
0 3 * * * cd /path/to/blog-title-finder && /path/to/venv/bin/python -m blog_crawler.main --days 1
```

## 확장 기능

### 새로운 플랫폼 추가하기

1. `blog_crawler/crawlers/` 폴더에 새 크롤러 파일 생성
2. `BaseCrawler`를 상속받아 구현
3. `main.py`의 `CRAWLER_MAP`에 추가

예시:
```python
from crawlers.base import BaseCrawler

class MyPlatformCrawler(BaseCrawler):
    def fetch_posts(self, start_date=None, end_date=None):
        # 크롤링 로직 구현
        posts = []
        # ...
        return posts
```

### 분석 기능 확장

- 월별/주별 포스팅 빈도 분석
- 가장 활발한 요일/시간 찾기
- 게시글 GAP(공백 기간) 분석
- 경쟁 블로그와 비교 분석

## 주의사항

### 크롤링 관련

- **robots.txt 준수**: 각 플랫폼의 robots.txt를 확인하세요
- **요청 제한**: `delay` 설정으로 요청 간 간격을 조절하세요
- **차단 방지**: 너무 잦은 요청은 IP 차단을 유발할 수 있습니다

### 네이버 블로그

- RSS가 비활성화된 경우 HTML 파싱을 시도합니다
- 모바일 페이지를 크롤링하여 차단 위험을 줄입니다
- 동적 로딩이 많은 경우 Playwright 도입을 고려하세요

### 데이터 관리

- 데이터베이스는 자동으로 중복을 제거합니다
- 정기적으로 데이터베이스를 백업하세요
- 오래된 로그 파일은 수동으로 삭제하세요

## 트러블슈팅

### RSS 피드를 찾을 수 없음

- 블로그 설정에서 RSS가 활성화되어 있는지 확인
- URL이 정확한지 확인 (trailing slash 등)

### 크롤링 실패

- 로그 파일 확인: `blog_crawler/logs/error_YYYYMMDD.log`
- 네트워크 연결 상태 확인
- 블로그가 정상적으로 접근 가능한지 확인

### 엑셀 파일 생성 오류

- openpyxl 패키지가 설치되어 있는지 확인
- 출력 디렉토리에 쓰기 권한이 있는지 확인

## 라이선스

이 프로젝트는 개인적, 상업적 용도로 자유롭게 사용 가능합니다.

## 기여

버그 리포트, 기능 제안, Pull Request 환영합니다!

## 연락처

문의사항이나 제안사항이 있으시면 이슈를 등록해주세요.

---

**Happy Blogging!** 📝✨
