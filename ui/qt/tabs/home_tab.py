"""
Home Tab Module
SID 기반 장비 조회 및 신규 등록 워크플로우
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QGridLayout, QFrame, QComboBox, 
    QMessageBox, QFileDialog, QDateEdit, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QFont
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional

from utils.excel_parser import parse_checklist_excel


class HomeTab(QWidget):
    """Home 탭 - SID 조회 및 등록"""
    
    # 시그널 정의
    equipment_selected = Signal(dict)  # 장비 선택됨 (조회 성공)
    registration_requested = Signal(dict, pd.DataFrame) # 등록 요청 (정보, 측정데이터)
    
    def __init__(self, required_config_fields: List[str]):
        super().__init__()
        self.required_config_fields = required_config_fields
        self.equipment_config = {}
        self.loaded_equipment_info = {}
        self.loaded_measurement_data = pd.DataFrame()
        
        self.init_ui()
        
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # === 1. SID 조회 섹션 ===
        self.create_search_section(layout)
        
        # === 2. 결과/등록 영역 (스크롤 가능) ===
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(20)
        
        # 초기 안내 메시지
        self.info_label = QLabel("장비 SID를 입력하고 조회하세요.")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setStyleSheet("color: #a0a0a0; font-size: 14px; margin-top: 50px;")
        self.content_layout.addWidget(self.info_label)
        
        # 등록 폼 (초기에는 숨김)
        self.create_registration_form()
        self.registration_group.setVisible(False)
        self.content_layout.addWidget(self.registration_group)
        
        self.content_layout.addStretch()
        scroll.setWidget(self.content_widget)
        
        layout.addWidget(scroll)
        
    def create_search_section(self, parent_layout):
        """SID 조회 섹션"""
        container = QFrame()
        container.setStyleSheet("background-color: #2d2d2d; border-radius: 8px;")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        
        lbl = QLabel("🔍 장비 SID:")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))
        
        self.sid_input = QLineEdit()
        self.sid_input.setPlaceholderText("예: D160033-140725")
        self.sid_input.setMinimumHeight(40)
        self.sid_input.setFont(QFont("Segoe UI", 11))
        self.sid_input.returnPressed.connect(self.on_search_clicked)
        
        search_btn = QPushButton("조회")
        search_btn.setMinimumHeight(40)
        search_btn.setMinimumWidth(100)
        search_btn.setFont(QFont("Segoe UI", 11, QFont.Bold))
        search_btn.clicked.connect(self.on_search_clicked)
        
        layout.addWidget(lbl)
        layout.addWidget(self.sid_input)
        layout.addWidget(search_btn)
        
        parent_layout.addWidget(container)
        
    def create_registration_form(self):
        """신규 등록 폼 생성"""
        self.registration_group = QGroupBox("📋 신규 장비 등록")
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 30, 20, 20)
        
        # 1. 파일 선택
        file_layout = QHBoxLayout()
        self.file_path_input = QLineEdit()
        self.file_path_input.setPlaceholderText("Checklist Excel 파일을 선택하세요 (자동 정보 추출)")
        self.file_path_input.setReadOnly(True)
        self.file_path_input.setMinimumHeight(36)
        
        browse_btn = QPushButton("📂 파일 찾기")
        browse_btn.setMinimumHeight(36)
        browse_btn.clicked.connect(self.browse_file)
        
        file_layout.addWidget(self.file_path_input)
        file_layout.addWidget(browse_btn)
        layout.addLayout(file_layout)
        
        # 2. 장비 정보 (자동 추출)
        info_group = QGroupBox("장비 기본 정보")
        info_layout = QGridLayout()
        
        self.info_labels = {}
        fields = ['SID', 'Model', 'End User', 'Production Engineer']
        keys = ['sid', 'model', 'end_user', 'production_engineer']
        
        for i, (field, key) in enumerate(zip(fields, keys)):
            lbl = QLabel(f"{field}:")
            val = QLabel("-")
            val.setFont(QFont("Segoe UI", 10, QFont.Bold))
            self.info_labels[key] = val
            
            info_layout.addWidget(lbl, i // 2, (i % 2) * 2)
            info_layout.addWidget(val, i // 2, (i % 2) * 2 + 1)
            
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # 3. 장비 구성 (필수)
        config_group = QGroupBox("장비 구성 선택 (필수*)")
        config_layout = QGridLayout()
        
        self.config_combos = {}
        for i, field in enumerate(self.required_config_fields):
            lbl = QLabel(f"{field}:")
            combo = QComboBox()
            combo.addItem("선택하세요")
            combo.currentTextChanged.connect(lambda t, f=field: self.on_config_change(f, t))
            self.config_combos[field] = combo
            
            config_layout.addWidget(lbl, i // 2, (i % 2) * 2)
            config_layout.addWidget(combo, i // 2, (i % 2) * 2 + 1)
            
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # 4. 생산 일정 (필수)
        schedule_group = QGroupBox("생산 일정 (필수*)")
        schedule_layout = QHBoxLayout()
        
        # 시작일
        schedule_layout.addWidget(QLabel("시작일:"))
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate())
        schedule_layout.addWidget(self.start_date_edit)
        
        # 종료 예정일
        schedule_layout.addWidget(QLabel("종료 예정일:"))
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate().addDays(7))
        schedule_layout.addWidget(self.end_date_edit)
        
        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)
        
        # 5. 등록 버튼
        self.register_btn = QPushButton("✅ 장비 등록 및 시작")
        self.register_btn.setMinimumHeight(50)
        self.register_btn.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.register_btn.setEnabled(False)
        self.register_btn.clicked.connect(self.on_register_clicked)
        
        layout.addWidget(self.register_btn)
        
        self.registration_group.setLayout(layout)
        
    # ==================== 이벤트 핸들러 ====================
    
    def on_search_clicked(self):
        """SID 조회"""
        sid = self.sid_input.text().strip()
        if not sid:
            QMessageBox.warning(self, "경고", "SID를 입력하세요.")
            return
            
        # 부모(MainWindow)를 통해 API 호출해야 함 (여기서는 시그널만 발생시키거나, 
        # MainWindow에서 API Client를 주입받아야 함. 
        # 간단하게 MainWindow가 이 탭을 가지고 있으므로, MainWindow에서 처리하도록 설계)
        # 하지만 여기서는 UI 로직이므로, 조회 실패 시 등록 폼을 보여주는 로직이 필요함.
        # 따라서 MainWindow에서 search_sid 메서드를 호출하도록 시그널을 보냄.
        
        # 임시: MainWindow가 연결할 시그널
        self.search_requested.emit(sid)
        
    # 시그널 추가 정의
    search_requested = Signal(str)
    
    def show_registration_form(self, sid: str):
        """등록 폼 표시"""
        self.info_label.setText(f"❌ '{sid}' 장비를 찾을 수 없습니다.\n신규 등록을 진행해주세요.")
        self.info_label.setStyleSheet("color: #f44336; font-size: 14px; margin-top: 20px; font-weight: bold;")
        self.registration_group.setVisible(True)
        
        # SID 자동 입력 (가능하다면)
        # 엑셀 로드 시 덮어씌워질 수 있음
        
    def show_equipment_info(self, equipment_data: dict):
        """장비 정보 표시 (조회 성공)"""
        self.registration_group.setVisible(False)
        self.info_label.setText(f"✅ 장비 조회 성공: {equipment_data.get('model', 'Unknown')}")
        self.info_label.setStyleSheet("color: #4caf50; font-size: 14px; margin-top: 20px; font-weight: bold;")
        
        # 장비 선택 시그널 발생
        self.equipment_selected.emit(equipment_data)
        
    def browse_file(self):
        """파일 선택"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Excel 파일 선택", "", "Excel Files (*.xlsx)"
        )
        
        if file_path:
            self.file_path_input.setText(file_path)
            self.load_excel_file(file_path)
            
    def load_excel_file(self, filepath):
        """Excel 파싱"""
        try:
            equip_info, measurement_data = parse_checklist_excel(filepath)
            
            self.loaded_equipment_info = equip_info
            self.loaded_measurement_data = measurement_data
            
            # 정보 표시
            for key, label in self.info_labels.items():
                val = equip_info.get(key, '-')
                label.setText(str(val))
                
            # SID 입력창 업데이트
            if 'sid' in equip_info:
                self.sid_input.setText(equip_info['sid'])
                
            self.check_validation()
            
        except Exception as e:
            QMessageBox.critical(self, "오류", f"파일 파싱 실패: {e}")
            
    def on_config_change(self, field, value):
        """장비 구성 변경"""
        if value != "선택하세요":
            self.equipment_config[field] = value
        elif field in self.equipment_config:
            del self.equipment_config[field]
        self.check_validation()
        
    def check_validation(self):
        """유효성 검사"""
        valid = True
        
        # 1. 파일 로드 확인
        if self.loaded_measurement_data.empty:
            valid = False
            
        # 2. 장비 구성 확인
        if len(self.equipment_config) != len(self.required_config_fields):
            valid = False
            
        self.register_btn.setEnabled(valid)
        
    def on_register_clicked(self):
        """등록 버튼 클릭"""
        # 데이터 통합
        data = self.loaded_equipment_info.copy()
        data.update(self.equipment_config)
        data['start_date'] = self.start_date_edit.date().toString("yyyy-MM-dd")
        data['end_date'] = self.end_date_edit.date().toString("yyyy-MM-dd")
        
        self.registration_requested.emit(data, self.loaded_measurement_data)
