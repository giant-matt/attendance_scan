# Main entry point for the application
import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import SignatureGeneratorWindow

def main():
    """
    Application entry point.
    """
    app = QApplication(sys.argv)

    # Configure font for general GUI (optional, but good practice for Korean)
    # The actual Pretendard must be available on the system or bundled.
    # For robust cross-platform PySide6, a QFont can be set globally.
    # We rely on QFont's ability to pick a Korean font for simplicity here,
    # and focus on the CRITICAL reportlab font bundling.

    window = SignatureGeneratorWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()