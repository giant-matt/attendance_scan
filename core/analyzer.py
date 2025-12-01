# Data analysis module
import pandas as pd
from datetime import datetime

class DataAnalyzer:
    def analyze(self, df: pd.DataFrame, event_info: dict) -> str:
        """
        Performs all required statistical analysis and returns a formatted report string.
        """
        if df.empty:
            return "분석할 참석자 데이터가 없습니다."

        total_participants = len(df)
        report_lines = [
            f"[{event_info['프로그램명']}] 참석자 데이터 요약",
            f"총 참석자: {total_participants}명",
            f"생성일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        ]

        # 1. 단과대학별 (By College)
        report_lines.append("\n단과대학별 참여 현황:")
        college_stats = self._get_stats(df, '단과대학', total_participants)
        report_lines.extend(college_stats)

        # 2. 학부별 (By Department)
        report_lines.append("\n학부별 참여 현황:")
        dept_stats = self._get_stats(df, '학부', total_participants)
        report_lines.extend(dept_stats)

        # 3. 전공별 (By Major) - Top 10
        report_lines.append("\n전공별 참여 현황 (Top 10):")
        major_stats = self._get_stats(df, '전공', total_participants)
        report_lines.extend(major_stats[:10])

        # 4. 성별 (By Gender)
        report_lines.append("\n성별 참여 현황:")
        gender_stats = self._get_stats(df, '성별', total_participants)
        report_lines.extend(gender_stats)

        # 5. 학년별 (By Grade Level)
        report_lines.append("\n학년별 참여 현황:")
        grade_stats = self._get_stats(df, '학년', total_participants)
        report_lines.extend(grade_stats)
        
        report_lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

        return "\n".join(report_lines)

    def _get_stats(self, df: pd.DataFrame, column: str, total: int) -> list:
        """Calculates count and percentage for a given column."""
        stats = df[column].value_counts().sort_values(ascending=False)
        stats_list = []
        for name, count in stats.items():
            if pd.isna(name):
                name = "미정/누락"
            percent = (count / total) * 100 if total > 0 else 0
            stats_list.append(f"{name}: {count}명 ({percent:.1f}%)")
        return stats_list

    def _add_percentage(self, df: pd.DataFrame, total: int) -> pd.DataFrame:
        """Adds a percentage column to the DataFrame."""
        if total > 0:
            df['비율(%)'] = (df['인원(명)'] / total * 100).round(1)
        else:
            df['비율(%)'] = 0.0
            
        # Ensure '인원(명)' is integer
        if '인원(명)' in df.columns:
            df['인원(명)'] = df['인원(명)'].astype(int)
            
        return df

    def get_college_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Returns DataFrame for College statistics."""
        if df.empty:
            return pd.DataFrame(columns=['단과대학', '인원(명)', '비율(%)'])
        
        stats = df['단과대학'].value_counts().reset_index()
        stats.columns = ['단과대학', '인원(명)']
        return self._add_percentage(stats, len(df))

    def get_dept_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Returns DataFrame for Department statistics."""
        if df.empty:
            return pd.DataFrame(columns=['학부', '인원(명)', '비율(%)'])
        
        # Group by Dept only as per latest request image
        stats = df['학부'].value_counts().reset_index()
        stats.columns = ['학부', '인원(명)']
        return self._add_percentage(stats, len(df))

    def get_major_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Returns DataFrame for Major statistics."""
        if df.empty:
            return pd.DataFrame(columns=['전공', '인원(명)', '비율(%)'])
        
        # Group by Major only
        stats = df['전공'].value_counts().reset_index()
        stats.columns = ['전공', '인원(명)']
        return self._add_percentage(stats, len(df))

    def get_grade_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Returns DataFrame for Grade statistics."""
        if df.empty:
            return pd.DataFrame(columns=['학년', '인원(명)', '비율(%)'])
        
        stats = df['학년'].value_counts().reset_index()
        stats.columns = ['학년', '인원(명)']
        return self._add_percentage(stats, len(df))

    def get_gender_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Returns DataFrame for Gender statistics."""
        if df.empty:
            return pd.DataFrame(columns=['성별', '인원(명)', '비율(%)'])
        
        if '성별' not in df.columns:
             return pd.DataFrame(columns=['성별', '인원(명)', '비율(%)'])

        stats = df['성별'].value_counts().reset_index()
        stats.columns = ['성별', '인원(명)']
        return self._add_percentage(stats, len(df))