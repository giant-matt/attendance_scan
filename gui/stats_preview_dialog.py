from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QLabel
)
from PySide6.QtCore import Qt
import pandas as pd

class StatsPreviewDialog(QDialog):
    def __init__(self, df_merged, parent=None):
        super().__init__(parent)
        self.setWindowTitle("통계자료 미리 보기")
        self.setGeometry(200, 200, 800, 600)
        self.df_merged = df_merged
        
        # Initialize Analyzer
        from core.analyzer import DataAnalyzer
        self.analyzer = DataAnalyzer()
        
        self._setup_ui()
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # 1. Total Count Label
        total_count = len(self.df_merged)
        lbl_total = QLabel(f"총 참석자: {total_count}명")
        lbl_total.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(lbl_total)
        
        # 2. Tabs for each statistic
        tabs = QTabWidget()
        
        # Tab 1: 단과대학별인원
        df_college = self.analyzer.get_college_stats(self.df_merged)
        tabs.addTab(self._create_table_widget(df_college), "단과대학별인원")

        # Tab 2: 학부별인원
        df_dept = self.analyzer.get_dept_stats(self.df_merged)
        tabs.addTab(self._create_table_widget(df_dept), "학부별인원")
        
        # Tab 3: 전공별인원
        df_major = self.analyzer.get_major_stats(self.df_merged)
        tabs.addTab(self._create_table_widget(df_major), "전공별인원")
        
        # Tab 4: 학년별인원
        df_grade = self.analyzer.get_grade_stats(self.df_merged)
        tabs.addTab(self._create_table_widget(df_grade), "학년별인원")
        
        # Tab 5: 성별별인원
        df_gender = self.analyzer.get_gender_stats(self.df_merged)
        tabs.addTab(self._create_table_widget(df_gender), "성별별인원")
        
        layout.addWidget(tabs)
        
        # 3. Action Buttons
        btn_layout = QHBoxLayout()
        
        btn_copy = QPushButton("현재 시트 복사")
        btn_copy.setMinimumHeight(40)
        btn_copy.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        btn_copy.clicked.connect(self._copy_current_tab)
        
        btn_close = QPushButton("닫기")
        btn_close.setMinimumHeight(40)
        btn_close.clicked.connect(self.accept)
        
        btn_layout.addStretch(1) # Push buttons to the right
        btn_layout.addWidget(btn_copy)
        btn_layout.addWidget(btn_close)
        
        layout.addLayout(btn_layout)
        
        self.tabs = tabs # Store reference for access

    def _copy_current_tab(self):
        """Copies the content of the currently active table to clipboard."""
        from PySide6.QtGui import QGuiApplication
        
        current_widget = self.tabs.currentWidget()
        if not isinstance(current_widget, QTableWidget):
            return
            
        table = current_widget
        text_data = []
        
        # Headers
        headers = []
        for col in range(table.columnCount()):
            headers.append(table.horizontalHeaderItem(col).text())
        text_data.append("\t".join(headers))
        
        # Rows
        for row in range(table.rowCount()):
            row_data = []
            for col in range(table.columnCount()):
                item = table.item(row, col)
                row_data.append(item.text() if item else "")
            text_data.append("\t".join(row_data))
            
        clipboard = QGuiApplication.clipboard()
        clipboard.setText("\n".join(text_data))
        
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(self, "복사 완료", "현재 시트의 데이터가 클립보드에 복사되었습니다.")

    def _create_table_widget(self, df: pd.DataFrame) -> QTableWidget:
        """Creates a QTableWidget from a DataFrame."""
        table = QTableWidget()
        table.setRowCount(len(df))
        table.setColumnCount(len(df.columns))
        table.setHorizontalHeaderLabels(df.columns)
        
        for i, row in df.iterrows():
            for j, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignCenter)
                table.setItem(i, j, item)
                
        # Style
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.NoEditTriggers) # Read-only
        
        return table
