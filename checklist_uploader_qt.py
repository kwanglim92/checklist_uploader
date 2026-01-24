"""
NocoDB Checklist Uploader - PySide6 Version
메인 진입점
"""
import sys
from PySide6.QtWidgets import QApplication
from ui.qt.main_window import MainWindow


def main():
    """메인 함수"""
    app = QApplication(sys.argv)
    
    # 애플리케이션 정보
    app.setApplicationName("NocoDB Checklist Uploader")
    app.setOrganizationName("Production Team")
    app.setApplicationVersion("3.0.0-qt")
    
    # 메인 윈도우 생성
    window = MainWindow()
    window.show()
    
    # 이벤트 루프 실행
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
