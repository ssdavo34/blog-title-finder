"""
엑셀 파일 생성 모듈
"""
from pathlib import Path
from typing import List
from datetime import datetime
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from .models import Post
from ..utils.log import logger


class ExcelExporter:
    """엑셀 파일 익스포터"""

    def __init__(self, output_dir: str = 'blog_crawler/output'):
        """
        Args:
            output_dir: 출력 디렉토리
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_posts(
        self,
        posts: List[Post],
        filename: str = None,
        include_summary_sheet: bool = True,
        include_blog_sheets: bool = True
    ) -> str:
        """
        게시글 목록을 엑셀 파일로 내보내기

        Args:
            posts: Post 객체 리스트
            filename: 파일명 (없으면 자동 생성)
            include_summary_sheet: 전체 요약 시트 포함 여부
            include_blog_sheets: 블로그별 시트 포함 여부

        Returns:
            생성된 파일 경로
        """
        if not posts:
            logger.warning("No posts to export")
            return ""

        # 파일명 생성
        if not filename:
            filename = f"blog_posts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        if not filename.endswith('.xlsx'):
            filename += '.xlsx'

        output_path = self.output_dir / filename

        # DataFrame으로 변환
        df = self._posts_to_dataframe(posts)

        # 엑셀 파일 생성
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 1. 전체 요약 시트
            if include_summary_sheet:
                df_sorted = df.sort_values('Date', ascending=False)
                df_sorted.to_excel(writer, sheet_name='전체 요약', index=False)

            # 2. 블로그별 시트
            if include_blog_sheets:
                blog_names = df['BlogName'].unique()
                for blog_name in blog_names:
                    # 시트명은 최대 31자로 제한
                    sheet_name = blog_name[:31]
                    df_blog = df[df['BlogName'] == blog_name].sort_values('Date', ascending=False)
                    df_blog.to_excel(writer, sheet_name=sheet_name, index=False)

            # 3. 일자별 통계 시트
            stats_df = self._create_daily_stats(df)
            stats_df.to_excel(writer, sheet_name='일자별 통계', index=False)

        # 스타일 적용
        self._apply_styles(output_path)

        logger.info(f"Excel file created: {output_path}")
        return str(output_path)

    def _posts_to_dataframe(self, posts: List[Post]) -> pd.DataFrame:
        """Post 객체 리스트를 DataFrame으로 변환"""
        data = [post.to_excel_row() for post in posts]
        df = pd.DataFrame(data)

        # 날짜 컬럼을 datetime 타입으로 변환
        df['Date'] = pd.to_datetime(df['Date'])

        return df

    def _create_daily_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """일자별 통계 생성"""
        # 날짜별, 플랫폼별 게시글 수
        stats = df.groupby(['Date', 'Platform']).size().reset_index(name='Count')

        # 피벗 테이블 생성 (날짜 x 플랫폼)
        pivot = stats.pivot(index='Date', columns='Platform', values='Count').fillna(0)
        pivot['Total'] = pivot.sum(axis=1)
        pivot = pivot.reset_index()

        # 날짜 정렬
        pivot = pivot.sort_values('Date', ascending=False)

        return pivot

    def _apply_styles(self, file_path: Path):
        """엑셀 파일에 스타일 적용"""
        try:
            wb = load_workbook(file_path)

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]

                # 헤더 스타일
                header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
                header_font = Font(color='FFFFFF', bold=True, size=11)
                header_alignment = Alignment(horizontal='center', vertical='center')

                for cell in ws[1]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = header_alignment

                # 열 너비 자동 조정
                for column in ws.columns:
                    max_length = 0
                    column_letter = get_column_letter(column[0].column)

                    for cell in column:
                        try:
                            if cell.value:
                                max_length = max(max_length, len(str(cell.value)))
                        except:
                            pass

                    adjusted_width = min(max_length + 2, 50)  # 최대 50
                    ws.column_dimensions[column_letter].width = adjusted_width

                # URL 컬럼에 하이퍼링크 스타일 적용
                if 'URL' in [cell.value for cell in ws[1]]:
                    url_col = None
                    for idx, cell in enumerate(ws[1], 1):
                        if cell.value == 'URL':
                            url_col = idx
                            break

                    if url_col:
                        for row in range(2, ws.max_row + 1):
                            cell = ws.cell(row=row, column=url_col)
                            if cell.value:
                                cell.font = Font(color='0563C1', underline='single')

                # 틀 고정 (첫 행)
                ws.freeze_panes = 'A2'

            wb.save(file_path)
            logger.debug(f"Styles applied to: {file_path}")

        except Exception as e:
            logger.warning(f"Failed to apply styles: {e}")

    def export_to_csv(self, posts: List[Post], filename: str = None) -> str:
        """
        게시글 목록을 CSV 파일로 내보내기

        Args:
            posts: Post 객체 리스트
            filename: 파일명

        Returns:
            생성된 파일 경로
        """
        if not posts:
            logger.warning("No posts to export")
            return ""

        if not filename:
            filename = f"blog_posts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        if not filename.endswith('.csv'):
            filename += '.csv'

        output_path = self.output_dir / filename

        df = self._posts_to_dataframe(posts)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')  # BOM 추가로 한글 깨짐 방지

        logger.info(f"CSV file created: {output_path}")
        return str(output_path)
