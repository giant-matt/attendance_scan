# Data processing module
import pandas as pd
import io
import chardet

class DataProcessor:
    REQUIRED_MASTER_COLS = ['학번', '이름', '단과대학', '학부', '전공', '학년', '성별']
    REQUIRED_ATTENDANCE_COLS = ['학번', '서명시간']

    # Column name aliases for compatibility
    COLUMN_ALIASES = {
        '이름': ['성명', '이름'],
        '전공': ['학과', '전공', '트랙', '학과/전공'],
        '서명시간': ['로그시간', '시간', 'Time', 'Date', '참석시간']
    }

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalizes column names to standard format."""
        # Create a mapping of actual columns to normalized names
        for standard_name, aliases in self.COLUMN_ALIASES.items():
            for alias in aliases:
                if alias in df.columns and standard_name not in df.columns:
                    df = df.rename(columns={alias: standard_name})
                    break
        return df

    def _read_data_with_encoding(self, source, is_file=True):
        """Detects encoding and reads data from file path or text."""
        raw_data = None
        if is_file:
            with open(source, 'rb') as f:
                raw_data = f.read()
            encoding = chardet.detect(raw_data)['encoding']

            # Re-open file with detected encoding for pandas to read
            try:
                if source.endswith(('.xlsx', '.xls')):
                    # Skip initial rows that might be titles/headers, and handle merged cells
                    df = pd.read_excel(source, engine='openpyxl', header=0)
                    # Remove completely empty rows
                    df = df.dropna(how='all')
                    # Reset index after dropping rows
                    df = df.reset_index(drop=True)
                else: # .csv or other text file
                    df = pd.read_csv(source, encoding=encoding)
                    df = df.dropna(how='all')
                    df = df.reset_index(drop=True)
            except Exception as e:
                # Fallback to UTF-8 or EUC-KR if detection failed
                try:
                    if source.endswith(('.xlsx', '.xls')):
                        df = pd.read_excel(source, engine='openpyxl', header=0)
                        df = df.dropna(how='all')
                        df = df.reset_index(drop=True)
                    else:
                        df = pd.read_csv(source, encoding='utf-8')
                        df = df.dropna(how='all')
                        df = df.reset_index(drop=True)
                except Exception:
                    df = pd.read_csv(source, encoding='euc-kr')
                    df = df.dropna(how='all')
                    df = df.reset_index(drop=True)
        else: # Text paste
            # Assuming paste is typically UTF-8 or standard encoding, use StringIO
            data_io = io.StringIO(source)
            try:
                # Try to infer separator, default to tab/space/comma
                df = pd.read_csv(data_io, sep=r'[\t,; ]+', engine='python')
            except Exception as e:
                raise ValueError(f"텍스트 붙여넣기 데이터 형식 오류: {e}")

        return df

    def _validate_columns(self, df: pd.DataFrame, required_cols: list, name: str):
        """Checks if all required columns exist in the DataFrame."""
        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            actual_cols = ', '.join(df.columns.tolist())
            raise ValueError(
                f"{name} 데이터에 필수 컬럼이 누락되었습니다.\n"
                f"필요한 컬럼: {', '.join(required_cols)}\n"
                f"누락된 컬럼: {', '.join(missing)}\n"
                f"파일의 실제 컬럼: {actual_cols}"
            )
        return df

    def _clean_master_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans and prepares master data."""
        df['학번'] = df['학번'].astype(str).str.strip()
        df = df.dropna(subset=['학번', '이름'])
        df = df.drop_duplicates(subset=['학번'], keep='first')
        return df[self.REQUIRED_MASTER_COLS]

    def _clean_attendance_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans and prepares attendance data."""
        df['학번'] = df['학번'].astype(str).str.strip()
        df = df.dropna(subset=['학번'])
        # Keep the latest attendance time for each '학번' in case of duplicates
        if '서명시간' in df.columns:
             # Attempt flexible date/time parsing
            df['서명시간'] = pd.to_datetime(df['서명시간'], errors='coerce')
        else:
            df['서명시간'] = pd.NaT # Add '서명시간' column if missing for consistency
        
        # Remove records where '학번' is missing after cleaning
        df = df.dropna(subset=['학번'])
        
        return df[['학번', '서명시간']].drop_duplicates(subset=['학번'], keep='last')

    def load_master_data(self, file_path: str) -> pd.DataFrame:
        """Loads, validates, and cleans the master data file."""
        df = self._read_data_with_encoding(file_path)
        df = self._normalize_columns(df)
        df = self._validate_columns(df, self.REQUIRED_MASTER_COLS, "마스터")
        return self._clean_master_data(df)

    def load_attendance_file(self, file_path: str) -> pd.DataFrame:
        """Loads, validates, and cleans the attendance data file."""
        df = self._read_data_with_encoding(file_path)
        df = self._normalize_columns(df)
        
        # Attempt to handle Base64 encoded QR data if '학번' is missing
        if '학번' not in df.columns:
            df = self._try_decode_base64_columns(df)

        # Note: '서명시간' might be missing, so we're flexible on this column for attendance input
        # We only require '학번' for the join operation
        df = self._validate_columns(df, ['학번'], "참석 기록")
        return self._clean_attendance_data(df)

    def load_attendance_paste(self, text_data: str) -> pd.DataFrame:
        """Loads, validates, and cleans the attendance data from pasted text."""
        df = self._read_data_with_encoding(text_data, is_file=False)
        df = self._normalize_columns(df)
        
        # Attempt to handle Base64 encoded QR data if '학번' is missing
        if '학번' not in df.columns:
            df = self._try_decode_base64_columns(df)
            
        df = self._validate_columns(df, ['학번'], "참석 기록")
        return self._clean_attendance_data(df)

    def _try_decode_base64_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Iterates through columns to find Base64 encoded data and decodes it.
        If a decoded value looks like a Student ID, it creates/fills the '학번' column.
        """
        import base64
        import binascii

        for col in df.columns:
            # Skip if column is clearly not Base64 (e.g. numeric or datetime)
            if pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
                continue

            try:
                # Apply decoding to a sample to check
                sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else ""
                if isinstance(sample, str):
                    # Try decoding
                    decoded_bytes = base64.b64decode(sample, validate=True)
                    decoded_str = decoded_bytes.decode('utf-8').strip()
                    
                    # Heuristic: If decoded string is numeric (Student ID), this is the column
                    # You might need to adjust this regex/check based on actual QR format
                    if decoded_str.isdigit():
                        # It seems valid, apply to whole column
                        def decode_safe(x):
                            try:
                                return base64.b64decode(str(x)).decode('utf-8').strip()
                            except:
                                return x
                        
                        df['학번'] = df[col].apply(decode_safe)
                        print(f"Detected Base64 column '{col}', decoded to '학번'.")
                        break
            except (binascii.Error, UnicodeDecodeError, ValueError):
                continue
        
        return df

    def match_data(self, df_master: pd.DataFrame, df_attendance: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Performs a left join to match attendance records to master data.
        Returns the merged DataFrame and the unmatched attendance records.
        """
        if df_master.empty or df_attendance.empty:
            return pd.DataFrame(), df_attendance

        # Left Join: Keep all attendance records and try to find a match in master
        merged_df = pd.merge(
            df_attendance, 
            df_master, 
            on='학번', 
            how='left', 
            suffixes=('_attend', '_master')
        )

        # Identify unmatched attendance records (master data is NaN)
        unmatched_attendance = merged_df[merged_df['이름'].isna()][df_attendance.columns].copy()

        # Filter the merged_df to only include successful matches (non-NaN master data)
        merged_df = merged_df.dropna(subset=['이름']).reset_index(drop=True)

        return merged_df, unmatched_attendance