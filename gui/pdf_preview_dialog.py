from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
    QMessageBox, QFileDialog, QWidget
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtCore import QUrl, QDir
import shutil
import os

class PDFPreviewDialog(QDialog):
    def __init__(self, pdf_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDF 서명부 미리보기")
        self.setGeometry(150, 150, 900, 800)
        self.pdf_path = pdf_path
        
        self._setup_ui()
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # 1. PDF Viewer (WebEngine)
        self.web_view = QWebEngineView()
        self.web_view.settings().setAttribute(self.web_view.settings().WebAttribute.PluginsEnabled, True)
        self.web_view.settings().setAttribute(self.web_view.settings().WebAttribute.PdfViewerEnabled, True)
        
        # Load PDF
        file_url = QUrl.fromLocalFile(self.pdf_path)
        self.web_view.load(file_url)
        
        layout.addWidget(self.web_view)
        
        # 2. Action Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_save = QPushButton("PDF 파일로 저장")
        self.btn_save.setMinimumHeight(40)
        self.btn_save.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; font-size: 14px;")
        
        self.btn_close = QPushButton("닫기")
        self.btn_close.setMinimumHeight(40)
        
        btn_layout.addStretch(1)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_close)
        
        layout.addLayout(btn_layout)
        
        # Connections
        self.btn_save.clicked.connect(self._save_pdf)
        self.btn_close.clicked.connect(self.accept)
        
    def _save_pdf(self):
        """Saves the temporary PDF to a user-selected location."""
        save_path, _ = QFileDialog.getSaveFileName(
            self, "PDF 파일 저장", QDir.homePath(), 
            "PDF Files (*.pdf);;All Files (*)"
        )
        
        if save_path:
            try:
                shutil.copy2(self.pdf_path, save_path)
                QMessageBox.information(self, "성공", f"파일이 저장되었습니다:\n{save_path}")
                self.accept() # Close preview after saving
            except Exception as e:
                QMessageBox.critical(self, "오류", f"파일 저장 실패: {e}")
