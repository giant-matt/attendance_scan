# Excel generation module
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
import matplotlib.pyplot as plt
from matplotlib import font_manager
import os

class ExcelGenerator:
    def generate_excel(self, df_merged: pd.DataFrame, event_info: dict, analysis_report: str, output_path: str):
        """Generates an Excel file with raw data and specific statistics sheets."""
        from core.analyzer import DataAnalyzer
        analyzer = DataAnalyzer()

        # Create a new workbook
        wb = Workbook()
        wb.remove(wb.active) # Remove default sheet

        # 1. rawdata Sheet
        self._create_rawdata_sheet(wb, df_merged)

        # 2. Statistics Sheets
        # 단과대학별인원
        df_college = analyzer.get_college_stats(df_merged)
        self._create_simple_sheet(wb, "단과대학별인원", df_college)

        # 학부별인원
        df_dept = analyzer.get_dept_stats(df_merged)
        self._create_simple_sheet(wb, "학부별인원", df_dept)

        # 전공별인원
        df_major = analyzer.get_major_stats(df_merged)
        self._create_simple_sheet(wb, "전공별인원", df_major)

        # 학년별인원
        df_grade = analyzer.get_grade_stats(df_merged)
        self._create_simple_sheet(wb, "학년별인원", df_grade)

        # 성별별인원
        df_gender = analyzer.get_gender_stats(df_merged)
        self._create_simple_sheet(wb, "성별별인원", df_gender)

        # Save workbook
        wb.save(output_path)

    def _create_rawdata_sheet(self, wb: Workbook, df: pd.DataFrame):
        """Creates the 'rawdata' sheet."""
        ws = wb.create_sheet(title="rawdata")
        
        # Write header
        headers = list(df.columns)
        ws.append(headers)
        
        # Style header
        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')

        # Write data
        for r in dataframe_to_rows(df, index=False, header=False):
            ws.append(r)

    def _create_simple_sheet(self, wb: Workbook, title: str, df: pd.DataFrame):
        """Creates a sheet from a DataFrame with simple styling."""
        ws = wb.create_sheet(title=title)
        
        # Write header
        headers = list(df.columns)
        ws.append(headers)
        
        # Style header
        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")
        border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = border

        # Write data
        for r in dataframe_to_rows(df, index=False, header=False):
            ws.append(r)
            
        # Apply borders to data
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=len(headers)):
            for cell in row:
                cell.border = border
                cell.alignment = Alignment(horizontal='center')
        
        # Auto-adjust column widths
        for column_cells in ws.columns:
            length = max(len(str(cell.value) or "") for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = length + 5
