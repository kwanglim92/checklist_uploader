"""
Upload Tab Module
모듈별 진행률 대시보드 (QtCharts) 및 측정 데이터 확인
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QGridLayout, QFrame, QComboBox, 
    QProgressBar, QTableView, QHeaderView, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSortFilterProxyModel, QDate
from PySide6.QtGui import QFont, QStandardItemModel, QStandardItem, QColor, QPainter
from PySide6.QtCharts import (
    QChart, QChartView, QPieSeries, QBarSeries, QBarSet, 
    QBarCategoryAxis, QValueAxis, QPieSlice
)
import pandas as pd
from datetime import datetime


class UploadTab(QWidget):
    """Upload 탭 - 고급 대시보드 및 데이터 확인"""
    
    upload_requested = Signal()  # 업로드 버튼 클릭 시그널
    
    def __init__(self):
        super().__init__()
        self.measurement_data = pd.DataFrame()
        self.equipment_info = {}  # 일정 정보 포함
        self.init_ui()
        
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # === 1. 대시보드 섹션 (차트 + 일정) ===
        self.create_dashboard_section(layout)
        
        # === 2. 측정 데이터 테이블 ===
        self.create_table_section(layout)
        
        # === 3. 하단 액션 버튼 ===
        self.create_action_section(layout)
        
    def create_dashboard_section(self, parent_layout):
        """대시보드 섹션 (차트)"""
        group = QGroupBox("📊 생산 현황 대시보드")
        group.setMinimumHeight(350)
        layout = QHBoxLayout()
        layout.setSpacing(20)
        
        # 1. 전체 진행률 (Pie Chart)
        self.pie_chart_view = self.create_pie_chart()
        layout.addWidget(self.pie_chart_view, 1)
        
        # 2. 모듈별 진행률 (Bar Chart)
        self.bar_chart_view = self.create_bar_chart()
        layout.addWidget(self.bar_chart_view, 2)
        
        # 3. 일정 상태 (Card)
        self.schedule_card = self.create_schedule_card()
        layout.addWidget(self.schedule_card, 1)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_pie_chart(self):
        """Pie Chart 생성"""
        self.pie_series = QPieSeries()
        self.pie_series.setHoleSize(0.35)
        
        chart = QChart()
        chart.addSeries(self.pie_series)
        chart.setTitle("전체 진행률")
        chart.setTitleFont(QFont("Segoe UI", 10, QFont.Bold))
        chart.legend().setAlignment(Qt.AlignBottom)
        chart.legend().setFont(QFont("Segoe UI", 9))
        chart.setBackgroundBrush(Qt.NoBrush)
        chart.setTitleBrush(QColor("white"))
        chart.legend().setLabelColor(QColor("white"))
        
        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        chart_view.setStyleSheet("background-color: transparent;")
        
        return chart_view
        
    def create_bar_chart(self):
        """Bar Chart 생성"""
        self.bar_set = QBarSet("진행률 (%)")
        self.bar_set.setColor(QColor("#0e639c"))
        
        self.bar_series = QBarSeries()
        self.bar_series.append(self.bar_set)
        
        chart = QChart()
        chart.addSeries(self.bar_series)
        chart.setTitle("모듈별 진행률")
        chart.setTitleFont(QFont("Segoe UI", 10, QFont.Bold))
        chart.setAnimationOptions(QChart.SeriesAnimations)
        chart.setBackgroundBrush(Qt.NoBrush)
        chart.setTitleBrush(QColor("white"))
        chart.legend().setVisible(False)
        
        # 축 설정
        self.axis_x = QBarCategoryAxis()
        self.axis_x.setLabelsColor(QColor("white"))
        chart.addAxis(self.axis_x, Qt.AlignBottom)
        self.bar_series.attachAxis(self.axis_x)
        
        self.axis_y = QValueAxis()
        self.axis_y.setRange(0, 100)
        self.axis_y.setLabelsColor(QColor("white"))
        chart.addAxis(self.axis_y, Qt.AlignLeft)
        self.bar_series.attachAxis(self.axis_y)
        
        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        chart_view.setStyleSheet("background-color: transparent;")
        
        return chart_view
        
    def create_schedule_card(self):
        """일정 상태 카드"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border: 1px solid #3c3c3c;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # 제목
        title = QLabel("📅 일정 현황")
        title.setFont(QFont("Segoe UI", 11, QFont.Bold))
        title.setStyleSheet("border: none; color: white;")
        layout.addWidget(title)
        
        # 내용
        self.schedule_labels = {}
        fields = [
            ("시작일", "start_date"),
            ("종료 예정", "end_date"),
            ("남은 기간", "days_left"),
            ("상태", "status")
        ]
        
        for label, key in fields:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet("border: none; color: #a0a0a0;")
            val = QLabel("-")
            val.setFont(QFont("Segoe UI", 10, QFont.Bold))
            val.setStyleSheet("border: none; color: white;")
            val.setAlignment(Qt.AlignRight)
            
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(val)
            layout.addLayout(row)
            
            self.schedule_labels[key] = val
            
        layout.addStretch()
        
        # 상태 메시지
        self.status_message = QLabel("일정 정보 없음")
        self.status_message.setAlignment(Qt.AlignCenter)
        self.status_message.setStyleSheet("border: none; color: #a0a0a0; font-size: 12px;")
        layout.addWidget(self.status_message)
        
        return card
        
    def create_table_section(self, parent_layout):
        """측정 데이터 테이블 섹션"""
        group = QGroupBox("📋 측정 데이터 상세")
        layout = QVBoxLayout()
        
        # 필터 컨트롤
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("모듈 필터:"))
        self.module_filter_combo = QComboBox()
        self.module_filter_combo.addItem("전체 보기")
        self.module_filter_combo.currentTextChanged.connect(self.apply_filter)
        filter_layout.addWidget(self.module_filter_combo)
        
        filter_layout.addStretch()
        
        self.data_count_label = QLabel("총 0건")
        filter_layout.addWidget(self.data_count_label)
        
        layout.addLayout(filter_layout)
        
        # 테이블
        self.table_view = QTableView()
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSortingEnabled(True)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        self.table_view.setSelectionBehavior(QTableView.SelectRows)
        
        self.model = QStandardItemModel()
        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.model)
        self.proxy_model.setFilterKeyColumn(0)  # Module 컬럼 기준 필터링
        
        self.table_view.setModel(self.proxy_model)
        
        layout.addWidget(self.table_view)
        group.setLayout(layout)
        parent_layout.addWidget(group, 1)  # Stretch factor 1
        
    def create_action_section(self, parent_layout):
        """하단 액션 버튼 섹션"""
        layout = QHBoxLayout()
        
        # 진행률 바 (초기에는 숨김)
        self.upload_progress = QProgressBar()
        self.upload_progress.setVisible(False)
        self.upload_progress.setMinimumWidth(300)
        layout.addWidget(self.upload_progress)
        
        # 상태 메시지
        self.upload_status = QLabel("")
        layout.addWidget(self.upload_status)
        
        layout.addStretch()
        
        self.upload_btn = QPushButton("✅ NocoDB에 업로드")
        self.upload_btn.setEnabled(False)
        self.upload_btn.setMinimumHeight(45)
        self.upload_btn.setMinimumWidth(200)
        self.upload_btn.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.upload_btn.clicked.connect(self.upload_requested.emit)
        
        layout.addWidget(self.upload_btn)
        parent_layout.addLayout(layout)
        
    def update_upload_progress(self, value: int):
        """업로드 진행률 업데이트"""
        self.upload_progress.setVisible(True)
        self.upload_progress.setValue(value)
        
    def update_upload_status(self, message: str, error: bool = False):
        """업로드 상태 메시지 업데이트"""
        self.upload_status.setText(message)
        if error:
            self.upload_status.setStyleSheet("color: #f44336; font-weight: bold;")
        else:
            self.upload_status.setStyleSheet("color: #4caf50;")
            
    def set_upload_enabled(self, enabled: bool):
        """업로드 버튼 활성화/비활성화"""
        self.upload_btn.setEnabled(enabled)
        
    def update_data(self, df: pd.DataFrame, equip_info: dict = None):
        """데이터 업데이트"""
        self.measurement_data = df
        if equip_info:
            self.equipment_info = equip_info
        
        # 1. 차트 업데이트
        self.update_charts(df)
        
        # 2. 일정 업데이트
        self.update_schedule(self.equipment_info)
        
        # 3. 테이블 업데이트
        self.update_table(df)
        
        # 4. 필터 콤보박스 업데이트
        self.update_filter_combo(df)
        
        # 5. 업로드 버튼 활성화
        self.upload_btn.setEnabled(not df.empty)
        
    def update_charts(self, df: pd.DataFrame):
        """차트 데이터 갱신"""
        if df.empty:
            return
            
        # --- Pie Chart (전체) ---
        self.pie_series.clear()
        
        if 'PASS/FAIL' in df.columns:
            pass_count = len(df[df['PASS/FAIL'] == 'Pass'])
            fail_count = len(df[df['PASS/FAIL'] == 'Fail'])
            total = len(df)
            incomplete = total - (pass_count + fail_count)
            
            slice_pass = self.pie_series.append(f"PASS ({pass_count})", pass_count)
            slice_fail = self.pie_series.append(f"FAIL ({fail_count})", fail_count)
            slice_inc = self.pie_series.append(f"미완료 ({incomplete})", incomplete)
            
            slice_pass.setBrush(QColor("#4caf50"))
            slice_fail.setBrush(QColor("#f44336"))
            slice_inc.setBrush(QColor("#ff9800"))
            slice_inc.setExploded(True)
            
        # --- Bar Chart (모듈별) ---
        # 기존 데이터 제거
        self.bar_set.remove(0, self.bar_set.count())
        self.axis_x.clear()
        
        if 'Module' in df.columns and 'PASS/FAIL' in df.columns:
            modules = sorted(df['Module'].unique().astype(str))
            self.axis_x.append(modules)
            
            for module in modules:
                module_df = df[df['Module'] == module]
                total = len(module_df)
                passed = len(module_df[module_df['PASS/FAIL'] == 'Pass'])
                failed = len(module_df[module_df['PASS/FAIL'] == 'Fail'])
                completed = passed + failed
                progress = int((completed / total) * 100) if total > 0 else 0
                
                self.bar_set.append(progress)
                
    def update_schedule(self, info: dict):
        """일정 정보 업데이트"""
        start_date_str = info.get('start_date')
        end_date_str = info.get('end_date')
        
        self.schedule_labels['start_date'].setText(str(start_date_str))
        self.schedule_labels['end_date'].setText(str(end_date_str))
        
        if start_date_str and end_date_str:
            try:
                today = QDate.currentDate()
                end_date = QDate.fromString(end_date_str, "yyyy-MM-dd")
                
                days_left = today.daysTo(end_date)
                
                self.schedule_labels['days_left'].setText(f"{days_left}일")
                
                if days_left < 0:
                    self.schedule_labels['status'].setText("지연됨")
                    self.schedule_labels['status'].setStyleSheet("color: #f44336; font-weight: bold;")
                    self.status_message.setText(f"⚠️ 종료일로부터 {abs(days_left)}일 지났습니다.")
                    self.status_message.setStyleSheet("color: #f44336;")
                elif days_left <= 2:
                    self.schedule_labels['status'].setText("마감 임박")
                    self.schedule_labels['status'].setStyleSheet("color: #ff9800; font-weight: bold;")
                    self.status_message.setText("⚠️ 마감이 임박했습니다.")
                    self.status_message.setStyleSheet("color: #ff9800;")
                else:
                    self.schedule_labels['status'].setText("정상")
                    self.schedule_labels['status'].setStyleSheet("color: #4caf50; font-weight: bold;")
                    self.status_message.setText("✅ 일정이 여유롭습니다.")
                    self.status_message.setStyleSheet("color: #4caf50;")
                    
            except Exception as e:
                print(f"Date parse error: {e}")
                
    def update_table(self, df: pd.DataFrame):
        """테이블 데이터 업데이트"""
        self.model.clear()
        
        if df.empty:
            return
            
        # 컬럼 정의
        headers = ['Module', 'Check Items', 'Measurement', 'Criteria', 'PASS/FAIL']
        available_cols = [c for c in headers if c in df.columns]
        
        self.model.setHorizontalHeaderLabels(available_cols)
        
        # 데이터 채우기
        for _, row in df.iterrows():
            items = []
            for col in available_cols:
                val = str(row.get(col, ''))
                item = QStandardItem(val)
                
                if col == 'PASS/FAIL':
                    if val == 'Pass':
                        item.setForeground(QColor("#4caf50"))
                    elif val == 'Fail':
                        item.setForeground(QColor("#f44336"))
                        
                items.append(item)
            self.model.appendRow(items)
            
        self.table_view.resizeColumnsToContents()
        self.data_count_label.setText(f"총 {len(df)}건")
        
    def update_filter_combo(self, df: pd.DataFrame):
        """필터 콤보박스 업데이트"""
        current = self.module_filter_combo.currentText()
        self.module_filter_combo.blockSignals(True)
        self.module_filter_combo.clear()
        self.module_filter_combo.addItem("전체 보기")
        
        if 'Module' in df.columns:
            modules = sorted(df['Module'].unique().astype(str))
            self.module_filter_combo.addItems(modules)
            
        index = self.module_filter_combo.findText(current)
        if index >= 0:
            self.module_filter_combo.setCurrentIndex(index)
            
        self.module_filter_combo.blockSignals(False)
        
    def apply_filter(self, text):
        """필터 적용"""
        if text == "전체 보기":
            self.proxy_model.setFilterFixedString("")
        else:
            self.proxy_model.setFilterFixedString(text)
        
        count = self.proxy_model.rowCount()
        self.data_count_label.setText(f"표시 {count}건")
