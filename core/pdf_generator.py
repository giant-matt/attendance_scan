# PDF generation module
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, 
    Paragraph, Spacer, PageBreak
)
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

import os
import sys

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# --- CRITICAL KOREAN FONT REGISTRATION ---
# Must be bundled with the application
try:
    # Update paths to match actual file locations and extensions (.otf)
    medium_font_path = resource_path('resources/fonts/Pretendard-Medium.otf')
    bold_font_path = resource_path('resources/Pretendard-Bold.otf')
    
    pdfmetrics.registerFont(TTFont('Pretendard-Medium', medium_font_path))
    pdfmetrics.registerFont(TTFont('Pretendard-Bold', bold_font_path))
except Exception as e:
    print(f"Font loading failed: {e}")
    # Fallback
    pdfmetrics.registerFont(TTFont('FallbackFont', 'C:/Windows/Fonts/malgun.ttf'))
    pdfmetrics.registerFont(TTFont('FallbackFont-Bold', 'C:/Windows/Fonts/malgunbd.ttf'))
    PRETENDARD_FONT = 'FallbackFont'
    PRETENDARD_FONT_BOLD = 'FallbackFont-Bold'
else:
    PRETENDARD_FONT = 'Pretendard-Medium'
    PRETENDARD_FONT_BOLD = 'Pretendard-Bold'
# --- END FONT REGISTRATION ---


class PDFGenerator:
    # Page dimensions (A4 = 210mm x 297mm)
    PAGE_WIDTH, PAGE_HEIGHT = A4
    
    # Layout specifications (User Request: Top/Bottom 25mm, Left/Right 20mm)
    TOP_MARGIN = 25 * mm
    BOTTOM_MARGIN = 25 * mm
    LEFT_MARGIN = 20 * mm
    RIGHT_MARGIN = 20 * mm
    
    # Calculate usable width
    USABLE_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN

    # Table Column Widths - Use full usable width
    # Total 170mm
    COL_WIDTHS = [
        15 * mm,  # 연번
        45 * mm,  # 학부
        45 * mm,  # 전공
        30 * mm,  # 성명
        35 * mm,  # 로그시간
    ]
    
    # Rows per page constraints
    ROWS_FIRST_PAGE = 18
    ROWS_OTHER_PAGE = 23

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _setup_styles(self):
        """Sets up custom ParagraphStyles."""
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontName=PRETENDARD_FONT_BOLD,
            fontSize=16, # Changed to 16pt
            alignment=TA_CENTER,
            spaceAfter=3 * mm, # Reduced space after title
            leading=20
        )

        self.info_label_style = ParagraphStyle(
            'InfoLabel',
            fontName=PRETENDARD_FONT_BOLD,
            fontSize=11,
            alignment=TA_LEFT,
            leading=14
        )

        self.info_value_style = ParagraphStyle(
            'InfoValue',
            fontName=PRETENDARD_FONT,
            fontSize=11,
            alignment=TA_LEFT,
            leading=14
        )

        self.info_label_plain_style = ParagraphStyle(
            'InfoLabelPlain',
            fontName=PRETENDARD_FONT, # Non-bold
            fontSize=10,
            alignment=TA_CENTER, # Center aligned
            leading=12,
        )

        self.table_header_style = ParagraphStyle(
            'TableHeaderStyle',
            fontName=PRETENDARD_FONT_BOLD,
            fontSize=10,
            alignment=TA_CENTER,
            leading=12,
        )

        self.table_data_center_style = ParagraphStyle(
            'TableDataCenterStyle',
            fontName=PRETENDARD_FONT,
            fontSize=10,
            alignment=TA_CENTER,
            leading=12,
        )

        self.table_data_left_style = ParagraphStyle(
            'TableDataLeftStyle',
            fontName=PRETENDARD_FONT,
            fontSize=10,
            alignment=TA_LEFT,
            leftIndent=2 * mm, 
            leading=12,
        )

    def _get_first_page_header(self, event_info: dict) -> list:
        """Generates the header elements for the first page only."""
        elements = []

        # 1. Department (Top Right, outside the table)
        dept_style = ParagraphStyle(
            'DeptStyle',
            fontName=PRETENDARD_FONT_BOLD,
            fontSize=9, # Changed to 9pt
            alignment=TA_RIGHT,
            spaceAfter=5 * mm
        )
        elements.append(Paragraph(event_info['담당부서'], dept_style))
        elements.append(Spacer(1, 2 * mm)) # Reduced spacer after dept

        # 2. Title (Centered, Spaced out)
        title_text = "참  석  자  명  단"
        elements.append(Paragraph(title_text, self.title_style))
        # Removed Spacer here to put table immediately below title

        # 3. Info Block (Table with Grid)
        # Rows: 프로그램명, 운영일시 (담당부서는 위로 빠짐)
        # Labels: Non-bold, Center aligned
        
        info_data = [
            [Paragraph("프로그램명", self.info_label_plain_style), Paragraph(event_info['프로그램명'], self.table_data_center_style)],
            [Paragraph("운영일시", self.info_label_plain_style), Paragraph(event_info['날짜'], self.table_data_center_style)],
        ]

        # Column widths for Info Table (Label: 35mm, Value: Rest)
        info_col_widths = [35 * mm, self.USABLE_WIDTH - 35 * mm]
        
        info_table = Table(info_data, colWidths=info_col_widths)
        info_table.setStyle(TableStyle([
            # Horizontal Lines
            ('LINEABOVE', (0, 0), (-1, 0), 0.5, colors.black),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.black),
            
            # Vertical Line (Middle only)
            ('LINEAFTER', (0, 0), (0, -1), 0.5, colors.black),
            
            # Label Column Style (Gray Background, Center, Middle)
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F0F0F0')),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('VALIGN', (0, 0), (0, -1), 'MIDDLE'),
            
            # Value Column Style (Center Aligned as per image)
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('VALIGN', (1, 0), (1, -1), 'MIDDLE'),
            # Row Height padding
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]))
        
        elements.append(info_table)
        
        # 4. Double Line Effect (Spacer + Line)
        # The image shows a gap and then the data table. 
        # We'll add a spacer. The data table itself has a top border.
        elements.append(Spacer(1, 5 * mm)) 

        return elements

    def _get_table_data(self, df: pd.DataFrame, start_index: int, end_index: int) -> list:
        """Prepares the data list for a single table."""
        table_data = []
        
        # Table Header
        header_row = [
            Paragraph("연번", self.table_header_style),
            Paragraph("학부", self.table_header_style),
            Paragraph("전공", self.table_header_style),
            Paragraph("성명", self.table_header_style),
            Paragraph("로그시간", self.table_header_style)
        ]
        table_data.append(header_row)

        # Data Rows
        for idx in range(start_index, end_index):
            row = df.iloc[idx]

            # Format 서명시간 -> 로그시간
            sign_time = ""
            if pd.notna(row.get('서명시간')):
                try:
                    sign_time = pd.to_datetime(row['서명시간']).strftime('%H:%M:%S') # Time only? or Full date? Image says "로그 시간". Usually time.
                    # If date is needed: '%Y-%m-%d %H:%M:%S'
                    # Let's use full format for safety, or just time if date is in header.
                    # Given "운영일시" is in header, maybe just Time is enough? 
                    # But if it spans multiple days... let's stick to full or just time.
                    # Let's use Time only for cleaner look if date is fixed, but safe is full.
                    # Re-reading user request: just "로그시간".
                    # Let's use %H:%M:%S for now as it's cleaner.
                    sign_time = pd.to_datetime(row['서명시간']).strftime('%Y-%m-%d %H:%M')
                except:
                    sign_time = str(row['서명시간'])

            data_row = [
                Paragraph(str(idx + 1), self.table_data_center_style), # 연번
                Paragraph(str(row['학부']), self.table_data_center_style),
                Paragraph(str(row['전공']), self.table_data_center_style), # 전공 Center aligned looks better if short
                Paragraph(str(row['이름']), self.table_data_center_style),   # 성명 (mapped from 이름)
                Paragraph(sign_time, self.table_data_center_style), # 로그시간
            ]
            table_data.append(data_row)
            
        return table_data

    def _get_table_style(self, num_rows: int) -> TableStyle:
        """Generates the TableStyle."""
        return TableStyle([
            # Horizontal Lines: Top of header, and below every row
            ('LINEABOVE', (0, 0), (-1, 0), 0.5, colors.black),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.black),
            
            # Vertical Lines: Internal only (After col 0 to second-to-last col)
            # This avoids drawing lines on the far left and far right
            ('LINEAFTER', (0, 0), (-2, -1), 0.5, colors.black),
            
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0F0F0')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, num_rows), 6),
            ('TOPPADDING', (0, 0), (-1, num_rows), 6),
        ])

    def generate_story(self, df_merged: pd.DataFrame, event_info: dict) -> list:
        """
        Creates the full Story list.
        Page 1: Header + 15 rows.
        Page 2+: 18 rows.
        """
        story = []
        num_records = len(df_merged)
        
        # --- First Page ---
        story.extend(self._get_first_page_header(event_info))
        
        first_page_end = min(self.ROWS_FIRST_PAGE, num_records)
        if first_page_end > 0:
            table_data = self._get_table_data(df_merged, 0, first_page_end)
            # Row height calculation: 
            # We want to fill space? Or fixed height?
            # User said "15 rows". Let's use a comfortable fixed height.
            # 12mm is standard.
            row_heights = [10 * mm] * len(table_data) # Header + Data
            # Header might need more? No, 10mm is fine.
            
            table = Table(table_data, colWidths=self.COL_WIDTHS, rowHeights=row_heights)
            table.setStyle(self._get_table_style(len(table_data)-1))
            story.append(table)

        # --- Subsequent Pages ---
        current_idx = self.ROWS_FIRST_PAGE
        while current_idx < num_records:
            story.append(PageBreak())
            
            end_idx = min(current_idx + self.ROWS_OTHER_PAGE, num_records)
            table_data = self._get_table_data(df_merged, current_idx, end_idx)
            
            row_heights = [10 * mm] * len(table_data)
            table = Table(table_data, colWidths=self.COL_WIDTHS, rowHeights=row_heights)
            table.setStyle(self._get_table_style(len(table_data)-1))
            story.append(table)
            
            current_idx += self.ROWS_OTHER_PAGE
            
        return story

    def _page_template(self, canvas, doc):
        """Page template for page numbers."""
        canvas.saveState()
        
        # Page Number: Center-aligned at bottom
        page_num = canvas.getPageNumber()
        page_num_str = f"- {page_num} -"
        canvas.setFont(PRETENDARD_FONT, 10)
        canvas.drawCentredString(
            self.PAGE_WIDTH / 2,
            10 * mm, 
            page_num_str
        )

        canvas.restoreState()

    def build_pdf(self, story: list, output_path: str, event_info: dict):
        """Builds the final PDF document."""
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=self.LEFT_MARGIN,
            rightMargin=self.RIGHT_MARGIN,
            topMargin=self.TOP_MARGIN,
            bottomMargin=self.BOTTOM_MARGIN
        )

        doc.build(
            story,
            onFirstPage=self._page_template,
            onLaterPages=self._page_template
        )