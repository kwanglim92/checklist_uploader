"""
Main Tab Module
장비 정보, 구성 선택, 전체 진행률 모니터링
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QGridLayout, QFrame, QComboBox, 
    QProgressBar, QFileDialog, QSplitter, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
import pandas as pd
from typing import Dict, List

from utils.excel_parser import parse_checklist_excel


class MainTab(QWidget):
    """Main 탭 - 장비 생산 모니터링"""
    
    # 시그널 정의
    file_loaded = Signal(dict, pd.DataFrame)  # equip_info, measurement_data
    config_changed = Signal(dict)             # equipment_config
    
    def __init__(self, required_config_fields: List[str]):
        super().__init__()
        self.required_config_fields = required_config_fields
        self.equipment_config = {}
        self.init_ui()
        
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # === 1. 파일 선택 섹션 ===
        self.create_file_section(layout)
        
        # === 2. 장비 정보 섹션 (대형 카드) ===
        self.create_info_section(layout)
        
        # === 3. 장비 구성 및 진행률 (스플릿) ===
        bottom_layout = QHBoxLayout()
        
        # 좌측: 장비 구성
        self.create_config_section(bottom_layout)
        
        # 우측: 전체 진행률
        self.create_progress_section(bottom_layout)
        
        layout.addLayout(bottom_layout)
        layout.addStretch()
        
    def create_file_section(self, parent_layout):
        """파일 선택 섹션"""
        group = QGroupBox("📁 Excel 파일 선택")
        layout = QHBoxLayout()
        
        self.file_path_input = QLineEdit()
        self.file_path_input.setPlaceholderText("Industrial Check List 파일을 선택하세요 (.xlsx)")
        self.file_path_input.setReadOnly(True)
        self.file_path_input.setMinimumHeight(40)
        self.file_path_input.setFont(QFont("Segoe UI", 10))
        
        browse_btn = QPushButton("찾아보기")
        browse_btn.setMinimumHeight(40)
        browse_btn.setMinimumWidth(120)
        browse_btn.setFont(QFont("Segoe UI", 10, QFont.Bold))
        browse_btn.clicked.connect(self.browse_file)
        
        layout.addWidget(self.file_path_input)
        layout.addWidget(browse_btn)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_info_section(self, parent_layout):
        """장비 정보 섹션"""
        group = QGroupBox("📋 장비 기본 정보")
        layout = QGridLayout()
        layout.setSpacing(15)
        
        # 정보 필드 정의
        self.info_labels = {}
        info_fields = [
            ('SID', 'sid', 0, 0),
            ('Model', 'model', 0, 1),
            ('End User', 'end_user', 1, 0),
            ('End Date', 'end_date', 1, 1),
            ('Production Engineer', 'production_engineer', 2, 0),
            ('QC Engineer', 'qc_engineer', 2, 1),
            ('Checklist Version', 'checklist_version', 3, 0),
        ]
        
        for label_text, key, row, col in info_fields:
            # 라벨
            lbl = QLabel(label_text)
            lbl.setFont(QFont("Segoe UI", 10))
            lbl.setStyleSheet("color: #a0a0a0;")
            
            # 값
            val = QLabel("-")
            val.setFont(QFont("Segoe UI", 12, QFont.Bold))
            val.setStyleSheet("color: #ffffff; padding: 5px; background-color: #2d2d2d; border-radius: 4px;")
            val.setMinimumWidth(200)
            
            self.info_labels[key] = val
            
            # 레이아웃 배치 (라벨 + 값)
            container = QVBoxLayout()
            container.setSpacing(5)
            container.addWidget(lbl)
            container.addWidget(val)
            
            layout.addLayout(container, row, col)
            
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_config_section(self, parent_layout):
        """장비 구성 선택 섹션"""
        group = QGroupBox("⚙️ 장비 구성 선택 (필수)")
        layout = QVBoxLayout()
        
        grid = QGridLayout()
        grid.setSpacing(15)
        
        self.config_combos = {}
        fields = self.required_config_fields
        
        for i, field in enumerate(fields):
            row = i // 2
            col = i % 2
            
            lbl = QLabel(f"{field}:")
            lbl.setFont(QFont("Segoe UI", 10))
            
            combo = QComboBox()
            combo.addItem("선택하세요")
            combo.setMinimumHeight(30)
            combo.currentTextChanged.connect(lambda t, f=field: self.on_config_change(f, t))
            
            self.config_combos[field] = combo
            
            container = QVBoxLayout()
            container.setSpacing(5)
            container.addWidget(lbl)
            container.addWidget(combo)
            
            grid.addLayout(container, row, col)
            
        layout.addLayout(grid)
        layout.addStretch()
        
        # 상태 표시
        self.config_status = QLabel("❌ 필수 항목 미선택")
        self.config_status.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.config_status.setStyleSheet("color: #f44336; margin-top: 10px;")
        self.config_status.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(self.config_status)
        
        group.setLayout(layout)
        parent_layout.addWidget(group, 1)  # Stretch factor 1
        
    def create_progress_section(self, parent_layout):
        """전체 진행률 섹션"""
        group = QGroupBox("📈 전체 진행률 요약")
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # 원형 차트 대신 텍스트 기반 요약 (Phase 2)
        # Phase 3에서 QtCharts로 고도화 예정
        
        # 전체 진행률 바
        progress_container = QVBoxLayout()
        self.total_progress_bar = QProgressBar()
        self.total_progress_bar.setMinimumHeight(40)
        self.total_progress_bar.setValue(0)
        self.total_progress_bar.setFormat("%p%")
        self.total_progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                text-align: center;
                font-size: 14px;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #0e639c;
                border-radius: 5px;
            }
        """)
        
        self.progress_text = QLabel("0 / 0 항목 완료")
        self.progress_text.setAlignment(Qt.AlignCenter)
        self.progress_text.setFont(QFont("Segoe UI", 11, QFont.Bold))
        
        progress_container.addWidget(self.total_progress_bar)
        progress_container.addWidget(self.progress_text)
        
        layout.addLayout(progress_container)
        
        # 상세 통계
        stats_layout = QHBoxLayout()
        
        # 레이블 참조를 인스턴스 변수로 저장
        self.stat_pass_label = QLabel("0")
        self.stat_fail_label = QLabel("0")
        self.stat_incomplete_label = QLabel("0")
        
        stats_layout.addLayout(self.create_stat_box("PASS", self.stat_pass_label, "#4caf50"))
        stats_layout.addLayout(self.create_stat_box("FAIL", self.stat_fail_label, "#f44336"))
        stats_layout.addLayout(self.create_stat_box("미완료", self.stat_incomplete_label, "#ff9800"))
        
        layout.addLayout(stats_layout)
        layout.addStretch()
        
        group.setLayout(layout)
        parent_layout.addWidget(group, 1)  # Stretch factor 1
        
    def create_stat_box(self, title, value_label, color):
        """통계 박스 생성"""
        layout = QVBoxLayout()
        layout.setSpacing(5)
        
        lbl_title = QLabel(title)
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet(f"color: {color}; font-weight: bold;")
        
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        value_label.setStyleSheet("color: white;")
        
        layout.addWidget(lbl_title)
        layout.addWidget(value_label)
        
        return layout
        
    # ==================== 이벤트 핸들러 ====================
    
    def browse_file(self):
        """파일 선택"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Excel 파일 선택", "", "Excel Files (*.xlsx)"
        )
        
        if file_path:
            self.file_path_input.setText(file_path)
            self.load_excel_file(file_path)
            
    def load_excel_file(self, filepath):
        """Excel 파일 로드"""
        try:
            equipment_info, measurement_data = parse_checklist_excel(filepath)
            
            # 정보 업데이트
            for key, label in self.info_labels.items():
                value = equipment_info.get(key, '-')
                label.setText(str(value) if value else '-')
                
            # 통계 업데이트
            self.update_statistics(measurement_data)
            
            # 시그널 발생 (다른 탭으로 데이터 전달)
            self.file_loaded.emit(equipment_info, measurement_data)
            
        except Exception as e:
            # 에러 메시지 표시
            QMessageBox.critical(
                self, 
                "파일 로드 오류", 
                f"Excel 파일을 읽는 중 오류가 발생했습니다:\n\n{str(e)}"
            )
            print(f"Error loading file: {e}")  # 디버깅용
            import traceback
            traceback.print_exc()  # 상세 오류 출력
            
    def update_statistics(self, df: pd.DataFrame):
        """통계 및 진행률 업데이트"""
        if df.empty:
            return
            
        total = len(df)
        
        # PASS/FAIL 컬럼이 있다고 가정 (Excel 파서가 보장해야 함)
        # 실제 데이터에는 'PASS/FAIL' 컬럼이 있음
        if 'PASS/FAIL' in df.columns:
            pass_count = len(df[df['PASS/FAIL'] == 'Pass'])  # 대소문자 주의 (Pass/Fail)
            fail_count = len(df[df['PASS/FAIL'] == 'Fail'])
            # 미완료는 값이 없거나 Pass/Fail이 아닌 경우
            incomplete = total - (pass_count + fail_count)
        else:
            pass_count = 0
            fail_count = 0
            incomplete = total
            
        # 진행률 (완료된 항목 기준)
        completed = pass_count + fail_count
        progress = int((completed / total) * 100) if total > 0 else 0
        
        # UI 업데이트
        self.total_progress_bar.setValue(progress)
        self.progress_text.setText(f"{completed} / {total} 항목 완료")
        
        self.stat_pass_label.setText(str(pass_count))
        self.stat_fail_label.setText(str(fail_count))
        self.stat_incomplete_label.setText(str(incomplete))
        
    def on_config_change(self, field, value):
        """장비 구성 변경"""
        if value != "선택하세요":
            self.equipment_config[field] = value
        elif field in self.equipment_config:
            del self.equipment_config[field]
            
        selected = len(self.equipment_config)
        required = len(self.required_config_fields)
        
        if selected == required:
            self.config_status.setText(f"✅ {selected}/{required} 필수 항목 선택 완료")
            self.config_status.setStyleSheet("color: #4caf50; font-weight: bold; margin-top: 10px;")
        else:
            self.config_status.setText(f"❌ {selected}/{required} 필수 항목 선택됨")
            self.config_status.setStyleSheet("color: #f44336; font-weight: bold; margin-top: 10px;")
            
        self.config_changed.emit(self.equipment_config)
