"""
블로그 게시글 데이터 모델
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Post:
    """블로그 게시글 공통 데이터 모델"""
    platform: str  # "tistory", "wordpress", "naver", "blogger"
    blog_name: str  # 사용자가 지정한 블로그 이름
    title: str  # 글 제목
    url: str  # 글 링크
    published_at: datetime  # 발행일 (KST 기준)
    crawled_at: datetime = field(default_factory=datetime.now)  # 크롤링 시각
    extra: Dict[str, Any] = field(default_factory=dict)  # 카테고리, 태그 등 추가 정보

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        data = asdict(self)
        # datetime 객체를 문자열로 변환
        data['published_at'] = self.published_at.isoformat()
        data['crawled_at'] = self.crawled_at.isoformat()
        return data

    def to_excel_row(self) -> Dict[str, Any]:
        """엑셀 행 데이터로 변환"""
        return {
            'Date': self.published_at.strftime('%Y-%m-%d'),
            'Time': self.published_at.strftime('%H:%M:%S'),
            'Platform': self.platform,
            'BlogName': self.blog_name,
            'Title': self.title,
            'URL': self.url,
            'Category': self.extra.get('category', ''),
            'Tags': ', '.join(self.extra.get('tags', [])) if isinstance(self.extra.get('tags'), list) else ''
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Post':
        """딕셔너리에서 Post 객체 생성"""
        data = data.copy()
        # 문자열을 datetime 객체로 변환
        if isinstance(data.get('published_at'), str):
            data['published_at'] = datetime.fromisoformat(data['published_at'])
        if isinstance(data.get('crawled_at'), str):
            data['crawled_at'] = datetime.fromisoformat(data['crawled_at'])
        return cls(**data)


@dataclass
class BlogConfig:
    """블로그 설정 데이터 모델"""
    name: str
    platform: str
    url: str
    active: bool = True
    extra_config: Dict[str, Any] = field(default_factory=dict)

    def validate(self) -> bool:
        """설정 유효성 검증"""
        if not self.name or not self.platform or not self.url:
            return False
        if self.platform not in ['tistory', 'wordpress', 'naver', 'blogger']:
            return False
        if not self.url.startswith('http'):
            return False
        return True
