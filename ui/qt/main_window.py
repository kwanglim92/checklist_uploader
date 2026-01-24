"""
Main Window for PySide6 Version
NocoDB Production Management Tool - 생산 엔지니어용
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QTextEdit, QTabWidget,
    QFileDialog, QMessageBox, QComboBox, QGroupBox, QProgressBar,
    QTableView, QHeaderView, QFrame, QSplitter, QGridLayout,
    QSpacerItem, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QFont, QStandardItemModel, QStandardItem
import pandas as pd
from typing import Dict
from pathlib import Path

from config import get_config
from api.nocodb_client import NocoDBClient
from utils.excel_parser import parse_checklist_excel


from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QTabWidget, QMessageBox
)
from PySide6.QtCore import Qt
from pathlib import Path
import pandas as pd

from config import get_config
from api.nocodb_client import NocoDBClient
from ui.qt.tabs.main_tab import MainTab
from ui.qt.tabs.upload_tab import UploadTab
from ui.qt.tabs.home_tab import HomeTab
from ui.qt.tabs.data_viewer_tab import DataViewerTab
from ui.qt.tabs.settings_tab import SettingsTab


import threading
import time

class MainWindow(QMainWindow):
    """메인 윈도우 - 생산 엔지니어용 프로젝트 관리 도구"""
    
    # 업로드 관련 시그널
    upload_progress = Signal(int)
    upload_status = Signal(str, bool)  # message, is_error
    upload_finished = Signal(bool)     # success
    
    def __init__(self):
        super().__init__()
        
        # 설정 로드
        self.config = get_config()
        
        # NocoDB API 설정
        self.BASE_URL = self.config.BASE_URL
        self.API_TOKEN = self.config.API_TOKEN
        self.BASE_ID = self.config.BASE_ID
        self.TABLE_IDS = self.config.TABLE_IDS
        
        # API 클라이언트
        self.api_client = NocoDBClient(self.BASE_URL, self.API_TOKEN)
        
        # 데이터 저장
        self.equipment_info = {}
        self.measurement_data = pd.DataFrame()
        self.equipment_config = {}
        self.required_config_fields = self.config.REQUIRED_CONFIG_FIELDS
        
        self.init_ui()
        
        # 시그널 연결
        self.upload_progress.connect(self.upload_tab.update_upload_progress)
        self.upload_status.connect(self.upload_tab.update_upload_status)
        self.upload_finished.connect(self.on_upload_finished)
        
    def init_ui(self):
        """UI 초기화"""
        self.setWindowTitle("NocoDB Production Management Tool")
        self.setGeometry(100, 100, 1280, 800)
        self.setMinimumSize(1024, 768)
        
        # 다크 테마 적용
        self.load_stylesheet()
        
        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 메인 레이아웃
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # === 탭 위젯 ===
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        
        # 탭 1: Home (SID 조회/등록)
        self.home_tab = HomeTab(self.required_config_fields)
        self.home_tab.search_requested.connect(self.on_sid_search)
        self.home_tab.equipment_selected.connect(self.on_equipment_selected)
        self.home_tab.registration_requested.connect(self.on_register_equipment)
        self.tab_widget.addTab(self.home_tab, "🏠 Home")
        
        # 탭 2: Main (장비 정보 & 구성) - Home에서 선택 후 활성화
        self.main_tab = MainTab(self.required_config_fields)
        self.main_tab.file_loaded.connect(self.on_file_loaded)
        self.main_tab.config_changed.connect(self.on_config_changed)
        self.tab_widget.addTab(self.main_tab, "📋 Info")
        
        # 탭 3: Upload (대시보드)
        self.upload_tab = UploadTab()
        self.upload_tab.upload_requested.connect(self.on_upload_requested)
        self.tab_widget.addTab(self.upload_tab, "📤 Upload")
        
        # 탭 4: Data Viewer - visible_tables 적용
        visible_tables = getattr(self.config, 'VISIBLE_TABLES', ['Equipments', 'ChecklistRawData'])
        viewer_table_ids = {k: v for k, v in self.TABLE_IDS.items() if k in visible_tables}
        self.data_viewer_tab = DataViewerTab(self.api_client, viewer_table_ids)
        self.tab_widget.addTab(self.data_viewer_tab, "📊 Data Viewer")
        
        # 탭 5: Settings
        self.settings_tab = SettingsTab()
        self.settings_tab.theme_changed.connect(self.apply_theme)
        self.settings_tab.tables_changed.connect(self.update_visible_tables)
        self.tab_widget.addTab(self.settings_tab, "⚙️ Settings")
        
        main_layout.addWidget(self.tab_widget)
        
        # 상태바
        self.statusBar().showMessage("준비")
        
    def load_stylesheet(self, theme: str = None):
        """테마 스타일시트 로드"""
        if theme is None:
            theme = getattr(self.config, 'THEME', 'dark')
        
        theme_file = "dark_theme.qss" if theme == 'dark' else "light_theme.qss"
        qss_path = Path(__file__).parent / "styles" / theme_file
        
        if qss_path.exists():
            with open(qss_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())
    
    def apply_theme(self, theme: str):
        """테마 즉시 적용"""
        self.load_stylesheet(theme)
    
    def update_visible_tables(self, visible_tables: list):
        """Data Viewer에 표시할 테이블 업데이트"""
        viewer_table_ids = {k: v for k, v in self.TABLE_IDS.items() if k in visible_tables}
        
        # Data Viewer의 콤보박스 업데이트
        self.data_viewer_tab.table_ids = viewer_table_ids
        self.data_viewer_tab.table_combo.clear()
        self.data_viewer_tab.table_combo.addItems(list(viewer_table_ids.keys()))
        
        if viewer_table_ids:
            first_table = list(viewer_table_ids.keys())[0]
            self.data_viewer_tab.current_table_name = first_table
            self.data_viewer_tab.current_table_id = viewer_table_ids[first_table]
                
    # ==================== 이벤트 핸들러 ====================
    
    def on_sid_search(self, sid: str):
        """SID 조회 요청 처리"""
        self.statusBar().showMessage(f"SID 조회 중: {sid}...")
        
        # API 호출
        response = self.api_client.get_equipment_by_sid(self.TABLE_IDS["Equipments"], sid)
        
        if response.success and response.data.get('list'):
            # 조회 성공
            record = response.data['list'][0]
            self.home_tab.show_equipment_info(record)
            self.statusBar().showMessage(f"장비 조회 성공: {sid}")
        else:
            # 조회 실패 (등록 필요)
            self.home_tab.show_registration_form(sid)
            self.statusBar().showMessage(f"장비 미등록: {sid}")
            
    def on_equipment_selected(self, equipment_data: dict):
        """장비 선택됨 (조회 성공)"""
        self.equipment_info = equipment_data
        
        # Main 탭으로 정보 전달 (구현 필요)
        # self.main_tab.set_equipment_info(equipment_data)
        
        # Data Viewer 연동 (SID 검색)
        sid = equipment_data.get('sid')
        if sid:
            self.data_viewer_tab.search_by_sid(sid)
        
        # 탭 이동
        self.tab_widget.setCurrentWidget(self.upload_tab)

    def on_register_equipment(self, equipment_data, measurement_data):
        """신규 장비 등록 요청 처리"""
        self.equipment_info = equipment_data
        self.measurement_data = measurement_data
        
        # Upload 탭에 데이터 전달
        self.upload_tab.update_data(measurement_data, equipment_data)
        
        # Data Viewer 연동 (SID 검색)
        sid = equipment_data.get('sid')
        if sid:
            self.data_viewer_tab.search_by_sid(sid)
            
        # 탭 이동 (Upload 탭으로)
        self.tab_widget.setCurrentWidget(self.upload_tab)
        
        self.statusBar().showMessage(f"장비 등록 준비: {equipment_data.get('sid', 'N/A')}")

    def on_file_loaded(self, equip_info, measurement_data):
        """파일 로드 시그널 처리"""
        self.equipment_info = equip_info
        self.measurement_data = measurement_data
        
        # Upload 탭에 데이터 전달
        self.upload_tab.update_data(measurement_data)
        
        # Data Viewer 연동 (SID 검색)
        sid = equip_info.get('sid')
        if sid:
            self.data_viewer_tab.search_by_sid(sid)
        
        self.statusBar().showMessage(f"파일 로드 완료: {equip_info.get('sid', 'N/A')}")
        
    def on_config_changed(self, config):
        """장비 구성 변경 시그널 처리"""
        self.equipment_config = config
        
    def on_upload_requested(self):
        """업로드 요청 처리"""
        # 1. 검증
        if not self.equipment_info.get('sid'):
            QMessageBox.warning(self, "경고", "장비 정보가 없습니다.")
            return
            
        if self.measurement_data.empty:
            QMessageBox.warning(self, "경고", "업로드할 측정 데이터가 없습니다.")
            return
            
        # 장비 구성 확인 (이미 등록된 경우엔 필요 없을 수 있지만, 업데이트 로직이 있다면 필요)
        # 여기서는 신규 등록/업데이트 시 구성이 필수라고 가정
        if len(self.equipment_config) != len(self.required_config_fields):
            # 이미 등록된 장비 정보를 사용하는 경우(Home탭 검색)에는 config가 비어있을 수 있음.
            # 이 경우 기존 정보를 유지한다고 가정하거나, 필수라고 강제할 수 있음.
            # 현재 로직상 Main탭을 거치지 않으면 config가 비어있음.
            # Home탭에서 등록 시에는 config가 포함되어 equipment_info에 들어감.
            pass

        # 업로드 시작
        self.upload_tab.set_upload_enabled(False)
        self.upload_progress.emit(0)
        self.upload_status.emit("업로드 준비 중...", False)
        
        # 스레드 시작
        threading.Thread(target=self.process_upload, daemon=True).start()

    def process_upload(self):
        """백그라운드 업로드 프로세스"""
        try:
            # 1. 장비 정보 처리 (생성 또는 업데이트)
            self.upload_status.emit("장비 정보 처리 중...", False)
            
            # SID로 기존 장비 확인 (이미 ID가 있는지 확인)
            equip_id = self.equipment_info.get('Id')
            
            # 업로드할 장비 데이터 준비
            equip_payload = {}
            
            # 기본 정보 매핑
            basic_mapping = {
                'sid': 'Sid',
                'model': 'model',
                'end_user': 'end_user',
                'end_date': 'end_date',
                'production_engineer': 'production_engineer',
                'qc_engineer': 'qc_engineer',
                'checklist_version': 'checklist_version'
            }
            
            for excel_key, db_key in basic_mapping.items():
                if excel_key in self.equipment_info:
                    equip_payload[db_key] = self.equipment_info[excel_key]
            
            # 장비 구성 정보 추가
            equip_payload.update(self.equipment_config)
            
            # 승인 상태 초기화 (신규일 경우)
            if not equip_id:
                equip_payload['approval_status'] = 'pending'
            
            if equip_id:
                # 기존 장비 업데이트
                self.upload_status.emit(f"기존 장비 정보 업데이트 중... (ID: {equip_id})", False)
                response = self.api_client.update_record(self.TABLE_IDS['Equipments'], equip_id, equip_payload)
            else:
                # 신규 장비 생성
                self.upload_status.emit("신규 장비 정보 생성 중...", False)
                response = self.api_client.create_record(self.TABLE_IDS['Equipments'], equip_payload)
                
            if not response.success:
                raise Exception(f"장비 정보 처리 실패: {response.error}")
            
            # 생성/업데이트된 ID 확보
            if not equip_id and response.data:
                equip_id = response.data.get('Id')
                
            if not equip_id:
                raise Exception("장비 ID를 확보할 수 없습니다.")
                
            self.upload_progress.emit(10)
            
            # 2. 측정 데이터 업로드
            total_rows = len(self.measurement_data)
            self.upload_status.emit(f"측정 데이터 {total_rows}건 업로드 시작...", False)
            
            success_count = 0
            fail_count = 0
            
            for i, (idx, row) in enumerate(self.measurement_data.iterrows()):
                # 데이터 매핑 (NocoDB 실제 컬럼명 사용)
                record = {
                    'equipment': equip_id,  # Link to Equipment 테이블
                    'check_items': row.get('Check Items'),
                    'module': row.get('Module'),
                    'min': row.get('Min') if pd.notna(row.get('Min')) else None,
                    'max': row.get('Max') if pd.notna(row.get('Max')) else None,
                    'criteria': row.get('Criteria'),
                    'measurement': row.get('Measurement'),
                    'unit': row.get('Unit') if pd.notna(row.get('Unit')) else None,
                    'pass_fail': row.get('PASS/FAIL'),
                    'trend': row.get('Trend') if pd.notna(row.get('Trend')) else None
                }
                
                # API 호출
                response = self.api_client.create_record(self.TABLE_IDS['ChecklistRawData'], record)
                
                if response.success:
                    success_count += 1
                else:
                    fail_count += 1
                    print(f"Row {idx} upload failed: {response.error}")
                
                # 진행률 업데이트
                progress = 10 + int((i + 1) / total_rows * 90)
                self.upload_progress.emit(progress)
                
                if i % 5 == 0:
                    self.upload_status.emit(f"데이터 업로드 중... ({i+1}/{total_rows})", False)
            
            self.upload_progress.emit(100)
            
            result_msg = f"업로드 완료! (성공: {success_count}, 실패: {fail_count})"
            self.upload_status.emit(result_msg, False)
            self.upload_finished.emit(True)
            
        except Exception as e:
            self.upload_status.emit(f"오류 발생: {str(e)}", True)
            self.upload_finished.emit(False)
            
    def on_upload_finished(self, success):
        """업로드 완료 처리"""
        self.upload_tab.set_upload_enabled(True)
        if success:
            QMessageBox.information(self, "완료", "데이터 업로드가 성공적으로 완료되었습니다.")
        else:
            QMessageBox.critical(self, "실패", "데이터 업로드 중 오류가 발생했습니다.")

    def closeEvent(self, event):
        """애플리케이션 종료 시 처리"""
        # Data Viewer 탭의 스레드 정리
        if self.data_viewer_tab.thread is not None and self.data_viewer_tab.thread.isRunning():
            self.data_viewer_tab.thread.quit()
            self.data_viewer_tab.thread.wait(1000)
            
        # 업로드 스레드는 daemon=True로 설정되어 있어 자동 종료되지만,
        # 진행 중인 경우 경고를 띄우는 것이 좋음
        if not self.upload_tab.upload_btn.isEnabled():
            reply = QMessageBox.question(
                self, '종료 확인',
                '데이터 업로드가 진행 중입니다. 정말 종료하시겠습니까?\n(진행 중인 업로드는 중단됩니다)',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                event.ignore()
                return
                
        event.accept()
