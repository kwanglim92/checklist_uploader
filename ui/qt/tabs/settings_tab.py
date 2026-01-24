"""
Settings Tab Module
애플리케이션 설정 관리
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QFormLayout, QMessageBox, QSpinBox,
    QComboBox, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from config import get_config


class SettingsTab(QWidget):
    """Settings 탭 - 애플리케이션 설정"""
    
    # 시그널 정의
    settings_changed = Signal()  # 설정 변경됨
    theme_changed = Signal(str)  # 테마 변경됨
    tables_changed = Signal(list)  # 표시할 테이블 변경됨
    
    def __init__(self):
        super().__init__()
        self.config = get_config()
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # === 1. API 설정 (읽기 전용) ===
        api_group = QGroupBox("🔒 NocoDB API 설정 (읽기 전용)")
        api_layout = QFormLayout()
        api_layout.setSpacing(15)
        
        # Base URL - 읽기 전용
        self.base_url_input = QLineEdit()
        self.base_url_input.setMinimumHeight(35)
        self.base_url_input.setReadOnly(True)
        self.base_url_input.setStyleSheet("background-color: #2d2d30; color: #888;")
        api_layout.addRow("Base URL:", self.base_url_input)
        
        # API Token - 읽기 전용 + 마스킹
        self.token_input = QLineEdit()
        self.token_input.setMinimumHeight(35)
        self.token_input.setEchoMode(QLineEdit.Password)
        self.token_input.setReadOnly(True)
        self.token_input.setStyleSheet("background-color: #2d2d30; color: #888;")
        api_layout.addRow("API Token:", self.token_input)
        
        # Base ID - 읽기 전용
        self.base_id_input = QLineEdit()
        self.base_id_input.setMinimumHeight(35)
        self.base_id_input.setReadOnly(True)
        self.base_id_input.setStyleSheet("background-color: #2d2d30; color: #888;")
        api_layout.addRow("Base ID:", self.base_id_input)
        
        # 연결 테스트 버튼
        test_btn = QPushButton("🔍 연결 테스트")
        test_btn.setMinimumHeight(40)
        test_btn.clicked.connect(self.test_connection)
        api_layout.addRow("", test_btn)
        
        api_group.setLayout(api_layout)
        layout.addWidget(api_group)
        
        # === 2. 테이블 ID 설정 (체크박스 포함) ===
        table_group = QGroupBox("📋 테이블 설정 (체크박스 = Data Viewer에 표시)")
        table_layout = QFormLayout()
        table_layout.setSpacing(15)
        
        self.table_inputs = {}
        self.table_checkboxes = {}
        
        for table_name in ['Equipments', 'ChecklistRawData']:
            row_layout = QHBoxLayout()
            
            # 체크박스
            checkbox = QCheckBox()
            checkbox.setChecked(True)  # 기본값: 체크됨
            self.table_checkboxes[table_name] = checkbox
            row_layout.addWidget(checkbox)
            
            # 입력 필드 (읽기 전용)
            input_field = QLineEdit()
            input_field.setMinimumHeight(35)
            input_field.setReadOnly(True)
            input_field.setStyleSheet("background-color: #2d2d30; color: #888;")
            self.table_inputs[table_name] = input_field
            row_layout.addWidget(input_field, 1)
            
            table_layout.addRow(f"{table_name}:", row_layout)
        
        table_group.setLayout(table_layout)
        layout.addWidget(table_group)
        
        # === 3. UI 설정 ===
        ui_group = QGroupBox("🎨 UI 설정")
        ui_layout = QFormLayout()
        ui_layout.setSpacing(15)
        
        # 테마 선택
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["다크 모드", "라이트 모드"])
        self.theme_combo.setMinimumHeight(35)
        ui_layout.addRow("테마:", self.theme_combo)
        
        # 페이지 크기
        self.page_size_spin = QSpinBox()
        self.page_size_spin.setRange(10, 500)
        self.page_size_spin.setSingleStep(10)
        self.page_size_spin.setMinimumHeight(35)
        ui_layout.addRow("기본 페이지 크기:", self.page_size_spin)
        
        ui_group.setLayout(ui_layout)
        layout.addWidget(ui_group)
        
        # === 4. 버튼 영역 ===
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        save_btn = QPushButton("💾 저장")
        save_btn.setMinimumHeight(40)
        save_btn.setMinimumWidth(120)
        save_btn.setFont(QFont("Segoe UI", 10, QFont.Bold))
        save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(save_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
    def load_settings(self):
        """설정 로드"""
        self.base_url_input.setText(self.config.BASE_URL)
        self.token_input.setText(self.config.API_TOKEN)
        self.base_id_input.setText(self.config.BASE_ID)
        
        for table_name, input_field in self.table_inputs.items():
            input_field.setText(self.config.TABLE_IDS.get(table_name, ''))
            
        # 체크박스 상태 로드
        visible_tables = getattr(self.config, 'VISIBLE_TABLES', ['Equipments', 'ChecklistRawData'])
        for table_name, checkbox in self.table_checkboxes.items():
            checkbox.setChecked(table_name in visible_tables)
            
        # 테마 로드
        theme = getattr(self.config, 'THEME', 'dark')
        self.theme_combo.setCurrentIndex(0 if theme == 'dark' else 1)
            
        self.page_size_spin.setValue(self.config.DEFAULT_PAGE_SIZE)
        
    def save_settings(self):
        """설정 저장"""
        # 표시할 테이블 목록 업데이트
        visible_tables = [
            name for name, cb in self.table_checkboxes.items() if cb.isChecked()
        ]
        self.config.VISIBLE_TABLES = visible_tables
        
        # 테마 저장
        self.config.THEME = 'dark' if self.theme_combo.currentIndex() == 0 else 'light'
        
        # 페이지 크기
        self.config.DEFAULT_PAGE_SIZE = self.page_size_spin.value()
        
        # 파일로 저장
        import os
        config_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'config.json')
        self.config.save_to_file(config_path)
        
        # 시그널 발생
        self.tables_changed.emit(visible_tables)
        self.theme_changed.emit(self.config.THEME)
        self.settings_changed.emit()
        
        QMessageBox.information(self, "저장 완료", "설정이 저장되었습니다.")
        
    def get_visible_tables(self):
        """표시할 테이블 목록 반환"""
        return [name for name, cb in self.table_checkboxes.items() if cb.isChecked()]
        
    def test_connection(self):
        """API 연결 테스트"""
        from api.nocodb_client import NocoDBClient
        
        client = NocoDBClient(
            self.base_url_input.text().strip(),
            self.token_input.text().strip()
        )
        
        if client.test_connection():
            QMessageBox.information(self, "연결 성공", "✅ NocoDB 서버에 성공적으로 연결되었습니다!")
        else:
            QMessageBox.warning(self, "연결 실패", "❌ NocoDB 서버에 연결할 수 없습니다.")
