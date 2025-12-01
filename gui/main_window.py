# Main window GUI module
import pandas as pd
import os
from PySide6.QtCore import QDir, QThread, Signal, Slot
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QMainWindow, QVBoxLayout, QHBoxLayout, QGridLayout, QWidget,
    QLineEdit, QLabel, QPushButton, QProgressBar,
    QMessageBox, QFileDialog, QGroupBox, QRadioButton,
    QTextEdit, QSpacerItem, QSizePolicy
)

from core.data_processor import DataProcessor
from core.pdf_generator import PDFGenerator
from core.excel_generator import ExcelGenerator
from core.analyzer import DataAnalyzer
from gui.analysis_dialog import AnalysisDialog

# --- Worker Thread for Long Operations ---
class Worker(QThread):
    """
    Worker thread to handle time-consuming operations (Data Processing, PDF Generation)
    to keep the GUI responsive.
    """
    finished = Signal(bool, object) # Success, Result (str for error, dict for PDF result)
    progress = Signal(int)

    def __init__(self, action, data=None, parent=None):
        super().__init__(parent)
        self.action = action
        self.data = data
        self.processor = DataProcessor()
        self.pdf_gen = PDFGenerator()
        self.excel_gen = ExcelGenerator()
        self.analyzer = DataAnalyzer()
        self.df_master = None
        self.df_attendance = None
        self.event_info = None
        # Store result DataFrame here instead of emitting it
        self.result_df = None

    def set_data(self, df_master, df_attendance, event_info):
        self.df_master = df_master
        self.df_attendance = df_attendance
        self.event_info = event_info

    def run(self):
        try:
            if self.action == "process_master":
                df = self.processor.load_master_data(self.data['path'])
                self.result_df = df
                self.finished.emit(True, f"마스터 데이터 로드 성공. 총 {len(df)}명.")

            elif self.action == "process_attendance_file":
                df = self.processor.load_attendance_file(self.data['path'])
                self.result_df = df
                self.finished.emit(True, f"참석 기록 로드 성공. 총 {len(df)}개 기록.")

            elif self.action == "process_attendance_paste":
                df = self.processor.load_attendance_paste(self.data['text'])
                self.result_df = df
                self.finished.emit(True, f"참석 기록 로드 성공. 총 {len(df)}개 기록.")
            
            elif self.action == "generate_pdf" or self.action == "generate_excel":
                self.progress.emit(10)

                # 1. Data Matching
                merged_df, unmatched_attendance = self.processor.match_data(self.df_master, self.df_attendance)

                if merged_df.empty:
                    self.finished.emit(False, "데이터 매칭 결과, 유효한 참석자 기록이 없습니다. 학번을 확인하십시오.")
                    return

                self.progress.emit(30)

                # 2. Statistical Analysis
                analysis_report = self.analyzer.analyze(merged_df, self.event_info)

                self.progress.emit(50)

                # 3. Create safe filename
                import re
                from datetime import datetime
                safe_program_name = re.sub(r'[\\/:*?"<>|]', '_', self.event_info['프로그램명'])
                safe_date = re.sub(r'[\\/:*?"<>|()]', '_', self.event_info['날짜'])
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                base_name = f"서명부_{safe_program_name}_{safe_date}_{timestamp}"

                # 4. Generate PDF or Excel based on action
                if self.action == "generate_pdf":
                    file_path = os.path.join(self.data['output_dir'], f"{base_name}.pdf")
                    pdf_story = self.pdf_gen.generate_story(merged_df, self.event_info)
                    self.pdf_gen.build_pdf(pdf_story, file_path, self.event_info)
                else:  # generate_excel
                    file_path = os.path.join(self.data['output_dir'], f"{base_name}.xlsx")
                    self.excel_gen.generate_excel(merged_df, self.event_info, analysis_report, file_path)

                self.progress.emit(100)

                # The final message includes the analysis report and unmatched records
                report = {
                    'file_path': os.path.abspath(file_path),
                    'analysis_report': analysis_report,
                    'unmatched_count': len(unmatched_attendance),
                    'unmatched_data': unmatched_attendance.to_string(index=False)
                }

                self.finished.emit(True, report)

        except Exception as e:
            self.finished.emit(False, str(e))
        finally:
            self.progress.emit(0)


# --- Main Application Window ---
class SignatureGeneratorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF 서명부 생성기")
        self.setGeometry(100, 100, 700, 800)
        self.setWindowIcon(QIcon("resources/icons/icon.ico")) # Placeholder for icon

        # Enable drag and drop
        self.setAcceptDrops(True)

        # Data holders
        self.df_master = pd.DataFrame()
        self.df_attendance = pd.DataFrame()
        self.output_dir = ""  # Default output directory

        self._setup_ui()
        self._setup_connections()
        self._update_status()

    def _setup_ui(self):
        """Initializes the main window UI components."""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # 1. Event Info Section
        event_group = QGroupBox("프로그램 정보 입력")
        event_layout = QVBoxLayout()
        self.event_inputs = {}

        # 프로그램명
        h_layout = QHBoxLayout()
        label_widget = QLabel("프로그램명:")
        label_widget.setMinimumWidth(80)
        h_layout.addWidget(label_widget)
        line_edit = QLineEdit()
        line_edit.setPlaceholderText("예) 캡스톤디자인 어워드")
        line_edit.setToolTip("필수 입력: 프로그램명")
        line_edit.setMinimumHeight(35)
        line_edit.setStyleSheet("font-size: 13px; padding: 5px;")
        self.event_inputs["프로그램명"] = line_edit
        h_layout.addWidget(line_edit)
        event_layout.addLayout(h_layout)

        # 운영일시 (Key is kept as '날짜' for backend compatibility)
        h_layout = QHBoxLayout()
        label_widget = QLabel("운영일시:")
        label_widget.setMinimumWidth(80)
        h_layout.addWidget(label_widget)
        line_edit = QLineEdit()
        line_edit.setPlaceholderText("예) 2025. 00. 00.(요일) 00:00 ~ 00:00")
        line_edit.setToolTip("필수 입력: 운영일시")
        line_edit.setMinimumHeight(35)
        line_edit.setStyleSheet("font-size: 13px; padding: 5px;")
        self.event_inputs["날짜"] = line_edit
        h_layout.addWidget(line_edit)
        event_layout.addLayout(h_layout)

        # 담당부서
        h_layout = QHBoxLayout()
        label_widget = QLabel("담당부서:")
        label_widget.setMinimumWidth(80)
        h_layout.addWidget(label_widget)
        line_edit = QLineEdit()
        line_edit.setPlaceholderText("예) RISE사업단 융합인재양성센터")
        line_edit.setToolTip("필수 입력: 담당부서")
        line_edit.setMinimumHeight(35)
        line_edit.setStyleSheet("font-size: 13px; padding: 5px;")
        self.event_inputs["담당부서"] = line_edit
        h_layout.addWidget(line_edit)
        event_layout.addLayout(h_layout)

        event_group.setLayout(event_layout)
        main_layout.addWidget(event_group)

        # 2. Master Data Section
        master_group = QGroupBox("학생/직원 기본정보 (Master Data)")
        master_layout = QVBoxLayout()
        self.btn_load_master = QPushButton("학생/직원 기본정보 불러오기 (Excel/CSV)")
        self.btn_load_master.setToolTip("학번, 이름, 소속 등의 기본 정보 파일을 로드합니다.")
        self.btn_load_master.setMinimumHeight(45)
        self.btn_load_master.setStyleSheet("font-size: 14px; padding: 8px;")
        self.lbl_master_status = QLabel("Status: 파일 없음")
        master_layout.addWidget(self.btn_load_master)
        master_layout.addWidget(self.lbl_master_status)
        master_group.setLayout(master_layout)
        main_layout.addWidget(master_group)

        # 3. Attendance Data Section
        attendance_group = QGroupBox("참석 기록 데이터 (Attendance Data)")
        attendance_layout = QVBoxLayout()
        
        # File Load Button & Status
        self.btn_load_attendance = QPushButton("참석 기록 파일 업로드(CSV)")
        self.btn_load_attendance.setToolTip("학번, 서명시간 등의 참석 기록 파일을 로드합니다.")
        self.btn_load_attendance.setMinimumHeight(45)
        self.btn_load_attendance.setStyleSheet("font-size: 14px; padding: 8px;")
        self.lbl_attendance_status = QLabel("Status: 데이터 없음")

        attendance_layout.addWidget(self.btn_load_attendance)
        attendance_layout.addWidget(self.lbl_attendance_status)
        attendance_group.setLayout(attendance_layout)
        main_layout.addWidget(attendance_group)
        
        # 4. Output Directory Selection
        output_group = QGroupBox("결과물 저장 경로")
        output_layout = QHBoxLayout()
        self.btn_select_output = QPushButton("저장 경로 선택")
        self.btn_select_output.setMinimumHeight(45)
        self.btn_select_output.setStyleSheet("font-size: 14px; padding: 8px;")
        self.lbl_output_path = QLabel("경로: 선택되지 않음")
        output_layout.addWidget(self.btn_select_output)
        output_layout.addWidget(self.lbl_output_path, 1)
        output_group.setLayout(output_layout)
        main_layout.addWidget(output_group)

        # 5. Processing and Progress Section
        main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # Generation buttons layout (Grid Layout 2x2)
        button_layout = QGridLayout()
        button_layout.setSpacing(15) # Add spacing between buttons

        btn_font = QFont()
        btn_font.setPointSize(11) # Slightly smaller font for better fit
        btn_font.setBold(True)

        # PDF Theme Colors (Modern Indigo/Purple)
        pdf_preview_style = """
            QPushButton {
                background-color: #5C6BC0; 
                color: white; 
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover { background-color: #7986CB; } /* Lighter on hover */
            QPushButton:disabled { background-color: #9FA8DA; }
        """
        pdf_save_style = """
            QPushButton {
                background-color: #303F9F; 
                color: white; 
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover { background-color: #3F51B5; } /* Lighter on hover */
            QPushButton:disabled { background-color: #7986CB; }
        """

        # Excel Theme Colors (Modern Emerald/Teal)
        stats_preview_style = """
            QPushButton {
                background-color: #26A69A; 
                color: white; 
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover { background-color: #4DB6AC; } /* Lighter on hover */
            QPushButton:disabled { background-color: #80CBC4; }
        """
        excel_save_style = """
            QPushButton {
                background-color: #00695C; 
                color: white; 
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover { background-color: #26A69A; } /* Lighter on hover */
            QPushButton:disabled { background-color: #4DB6AC; }
        """

        # 1. PDF Preview Button (Row 0, Col 0)
        self.btn_preview_pdf = QPushButton("PDF 서명부 미리보기")
        self.btn_preview_pdf.setToolTip("생성될 PDF 서명부를 미리 확인합니다.")
        self.btn_preview_pdf.setFont(btn_font)
        self.btn_preview_pdf.setStyleSheet(pdf_preview_style)
        self.btn_preview_pdf.setEnabled(False)
        self.btn_preview_pdf.setMinimumHeight(50)
        button_layout.addWidget(self.btn_preview_pdf, 0, 0)

        # 2. PDF Save Button (Row 0, Col 1)
        self.btn_generate_pdf = QPushButton("PDF 서명부 저장")
        self.btn_generate_pdf.setToolTip("기본 정보와 참석 기록을 매칭하여 PDF를 생성하고 통계를 분석합니다.")
        self.btn_generate_pdf.setFont(btn_font)
        self.btn_generate_pdf.setStyleSheet(pdf_save_style)
        self.btn_generate_pdf.setEnabled(False)
        self.btn_generate_pdf.setMinimumHeight(50)
        button_layout.addWidget(self.btn_generate_pdf, 0, 1)

        # 3. Stats Preview Button (Row 1, Col 0)
        self.btn_preview_stats = QPushButton("통계자료 미리보기")
        self.btn_preview_stats.setToolTip("참석자 통계 자료를 미리 확인합니다.")
        self.btn_preview_stats.setFont(btn_font)
        self.btn_preview_stats.setStyleSheet(stats_preview_style)
        self.btn_preview_stats.setEnabled(False)
        self.btn_preview_stats.setMinimumHeight(50)
        button_layout.addWidget(self.btn_preview_stats, 1, 0)

        # 4. Excel Save Button (Row 1, Col 1)
        self.btn_generate_excel = QPushButton("통계자료 EXCEL 파일로 저장")
        self.btn_generate_excel.setToolTip("참석자 명단과 다양한 통계 자료를 Excel 파일로 저장합니다.")
        self.btn_generate_excel.setFont(btn_font)
        self.btn_generate_excel.setStyleSheet(excel_save_style)
        self.btn_generate_excel.setEnabled(False)
        self.btn_generate_excel.setMinimumHeight(50)
        button_layout.addWidget(self.btn_generate_excel, 1, 1)

        main_layout.addLayout(button_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        main_layout.addWidget(self.progress_bar)

        main_layout.addStretch(1) # Push everything up

    def _setup_connections(self):
        """Connects UI signals to slots."""
        self.btn_load_master.clicked.connect(self._load_master_data_prompt)
        self.btn_load_attendance.clicked.connect(self._load_attendance_data_prompt)
        self.btn_select_output.clicked.connect(self._select_output_directory)
        self.btn_generate_pdf.clicked.connect(lambda: self._start_generation('pdf'))
        self.btn_preview_pdf.clicked.connect(self._preview_pdf)
        self.btn_preview_stats.clicked.connect(self._preview_stats)
        self.btn_generate_excel.clicked.connect(lambda: self._start_generation('excel'))
        
    def _update_status(self):
        """Updates status labels based on loaded dataframes."""
        master_count = len(self.df_master)
        attend_count = len(self.df_attendance)

        self.lbl_master_status.setText(f"Status: 마스터 데이터 로드 완료. (총 {master_count}명)")
        if master_count == 0:
            self.lbl_master_status.setText("Status: 파일 없음")

        self.lbl_attendance_status.setText(f"Status: 참석 기록 로드 완료. (총 {attend_count}개 기록)")
        if attend_count == 0:
            self.lbl_attendance_status.setText("Status: 데이터 없음")

        is_ready = master_count > 0 and attend_count > 0
        # Output dir is not required for preview, but required for save
        self.btn_preview_pdf.setEnabled(is_ready)
        self.btn_preview_stats.setEnabled(is_ready)
        self.btn_generate_pdf.setEnabled(is_ready and self.output_dir != "")
        self.btn_generate_excel.setEnabled(is_ready and self.output_dir != "")

    def _select_output_directory(self):
        """Select output directory for results."""
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "결과물 저장 경로 선택",
            QDir.homePath(),
            QFileDialog.ShowDirsOnly
        )

        if output_dir:
            self.output_dir = output_dir
            self.lbl_output_path.setText(f"경로: {output_dir}")
            self._update_status()

    def _load_master_data_prompt(self):
        """Opens file dialog for master data and starts worker thread."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "마스터 데이터 파일 선택", QDir.homePath(), 
            "Data Files (*.xlsx *.xls *.csv);;All Files (*)"
        )
        if file_path:
            self.lbl_master_status.setText("Status: 마스터 데이터 로드 중...")
            self.progress_bar.setValue(20)
            self._start_worker("process_master", {'path': file_path}, self._handle_master_data_result)

    def _load_attendance_data_prompt(self):
        """Opens file dialog for attendance data and starts worker thread."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "참석 기록 파일 선택", QDir.homePath(), 
            "Data Files (*.xlsx *.xls *.csv);;All Files (*)"
        )
        if file_path:
            self.lbl_attendance_status.setText("Status: 참석 기록 파일 로드 중...")
            self.progress_bar.setValue(20)
            self._start_worker("process_attendance_file", {'path': file_path}, self._handle_attendance_data_result)

    def _start_worker(self, action, data, callback):
        """Initializes and starts a Worker thread."""
        self.worker = Worker(action, data)
        self.worker.finished.connect(callback)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.start()
        
    @Slot(bool, object)
    def _handle_master_data_result(self, success, result):
        self.progress_bar.setValue(0)
        if success:
            # Get DataFrame from worker's result_df attribute
            self.df_master = self.worker.result_df
            QMessageBox.information(self, "성공", result)
        else:
            QMessageBox.critical(self, "오류", f"마스터 데이터 로드 실패: {result}")
        self._update_status()

    @Slot(bool, object)
    def _handle_attendance_data_result(self, success, result):
        self.progress_bar.setValue(0)
        if success:
            # Get DataFrame from worker's result_df attribute
            self.df_attendance = self.worker.result_df
            QMessageBox.information(self, "성공", result)
        else:
            QMessageBox.critical(self, "오류", f"참석 기록 로드 실패: {result}")
        self._update_status()

    def _preview_pdf(self):
        """Generates a temporary PDF and shows it in a dialog."""
        event_info = {k: v.text().strip() for k, v in self.event_inputs.items()}
        
        if not event_info["프로그램명"] or not event_info["날짜"] or not event_info["담당부서"]:
            QMessageBox.warning(self, "경고", "프로그램 정보 (프로그램명, 운영일시, 담당부서)를 모두 입력하십시오.")
            return

        import tempfile
        temp_dir = tempfile.gettempdir()
        
        self.lbl_attendance_status.setText(f"Status: 미리보기 생성 중...")
        self.progress_bar.setValue(10)

        # Reuse worker logic but with temp dir
        self.worker = Worker("generate_pdf", {'output_dir': temp_dir})
        self.worker.set_data(self.df_master, self.df_attendance, event_info)
        self.worker.finished.connect(lambda success, result: self._handle_preview_result(success, result))
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.start()

    @Slot(bool, object)
    def _handle_preview_result(self, success, result):
        self.progress_bar.setValue(0)
        self.lbl_attendance_status.setText("Status: 데이터 로드 완료")
        
        if success:
            file_path = result['file_path']
            from gui.pdf_preview_dialog import PDFPreviewDialog
            preview_dialog = PDFPreviewDialog(file_path, self)
            preview_dialog.exec()
        else:
            QMessageBox.critical(self, "오류", f"미리보기 생성 실패: {result}")

    def _preview_stats(self):
        """Shows the statistics preview dialog."""
        if self.df_master.empty or self.df_attendance.empty:
            QMessageBox.warning(self, "경고", "마스터 데이터와 참석 기록을 모두 로드해야 합니다.")
            return

        self.lbl_attendance_status.setText(f"Status: 통계 미리보기 생성 중...")
        self.progress_bar.setValue(10)
        
        # Run merging in a separate thread to avoid freezing
        # We can reuse the worker with a custom action or just a new simple worker
        # For simplicity, let's use the existing worker structure if possible.
        # But since I don't want to modify Worker class blindly, I'll use DataProcessor directly here
        # assuming data isn't huge. If it is, we should use QThread.
        
        try:
            from core.data_processor import DataProcessor
            processor = DataProcessor()
            
            # Merge data
            df_merged, _ = processor.match_data(self.df_master, self.df_attendance)
            
            self.progress_bar.setValue(100)
            self.lbl_attendance_status.setText("Status: 데이터 로드 완료")
            
            from gui.stats_preview_dialog import StatsPreviewDialog
            dialog = StatsPreviewDialog(df_merged, self)
            dialog.exec()
            
            self.progress_bar.setValue(0)
            
        except Exception as e:
            self.progress_bar.setValue(0)
            QMessageBox.critical(self, "오류", f"통계 미리보기 실패: {e}")
            self.lbl_attendance_status.setText("Status: 오류 발생")

    def _start_generation(self, output_type):
        """Validates event info and starts the PDF/Excel generation worker."""
        # Get event info
        event_info = {k: v.text().strip() for k, v in self.event_inputs.items()}

        if not event_info["프로그램명"] or not event_info["날짜"] or not event_info["담당부서"]:
            QMessageBox.warning(self, "경고", "프로그램 정보 (프로그램명, 운영일시, 담당부서)를 모두 입력하십시오.")
            return

        if not self.output_dir:
            QMessageBox.warning(self, "경고", "결과물 저장 경로를 선택하십시오.")
            return

        self.progress_bar.setValue(5)
        file_type_text = "PDF" if output_type == 'pdf' else "Excel"
        self.lbl_attendance_status.setText(f"Status: 데이터 매칭 및 {file_type_text} 생성 중...")

        action = f"generate_{output_type}"
        self.worker = Worker(action, {'output_dir': self.output_dir})
        self.worker.set_data(self.df_master, self.df_attendance, event_info)
        self.worker.finished.connect(lambda success, result: self._handle_generation_result(success, result, output_type))
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.start()

    @Slot(bool, object)
    def _handle_generation_result(self, success, result, output_type):
        self.progress_bar.setValue(0)
        self.lbl_attendance_status.setText("Status: 데이터 로드 완료")

        if success:
            file_path = result['file_path']
            # analysis_report = result['analysis_report']
            # unmatched_count = result['unmatched_count']
            # unmatched_data = result['unmatched_data']

            file_type_text = "PDF" if output_type == 'pdf' else "Excel"
            
            msg = f"사용자가 정한 경로에 저장되었습니다.\n\n저장 경로:\n{file_path}"
            QMessageBox.information(self, "완료", msg)

        else:
            file_type_text = "PDF" if output_type == 'pdf' else "Excel"
            QMessageBox.critical(self, "오류", f"{file_type_text} 생성/분석 실패: {result}")

    def dragEnterEvent(self, event):
        """Handle drag enter event for drag and drop."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Handle drop event for drag and drop."""
        files = [url.toLocalFile() for url in event.mimeData().urls()]

        if not files:
            return

        file_path = files[0]

        # Determine if it's a master or attendance file based on dialog
        msgBox = QMessageBox(self)
        msgBox.setWindowTitle("파일 종류 선택")
        msgBox.setText(f"'{os.path.basename(file_path)}' 파일을 어떤 데이터로 로드하시겠습니까?")
        btnMaster = msgBox.addButton("마스터 데이터", QMessageBox.ButtonRole.YesRole)
        btnAttendance = msgBox.addButton("참석 기록", QMessageBox.ButtonRole.NoRole)
        msgBox.addButton("취소", QMessageBox.ButtonRole.RejectRole)
        msgBox.exec()

        if msgBox.clickedButton() == btnMaster:
            # Load as master data
            self.lbl_master_status.setText("Status: 마스터 데이터 로드 중...")
            self.progress_bar.setValue(20)
            self._start_worker("process_master", {'path': file_path}, self._handle_master_data_result)
        elif msgBox.clickedButton() == btnAttendance:
            # Load as attendance data
            self.lbl_attendance_status.setText("Status: 참석 기록 파일 로드 중...")
            self.progress_bar.setValue(20)
            self._start_worker("process_attendance_file", {'path': file_path}, self._handle_attendance_data_result)