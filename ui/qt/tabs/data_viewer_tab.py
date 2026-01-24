"""
Data Viewer Tab Module
NocoDB 데이터 조회, 검색, 필터링 및 페이지네이션
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QComboBox, QTableView, QHeaderView,
    QMessageBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QAbstractTableModel, QThread
from PySide6.QtGui import QFont, QStandardItemModel, QStandardItem, QColor
import pandas as pd
from typing import Dict, List, Any

class DataViewerTab(QWidget):
    """Data Viewer 탭 - NocoDB 데이터 조회"""
    
    def __init__(self, api_client, table_ids: Dict[str, str]):
        super().__init__()
        self.api_client = api_client
        self.table_ids = table_ids
        
        # 상태 변수
        self.current_table_name = "Equipments"
        self.current_table_id = self.table_ids.get("Equipments")
        self.current_page = 1
        self.page_size = 50
        self.total_records = 0
        self.total_pages = 1
        self.columns = []
        self.search_field = ""
        self.search_value = ""
        
        # 스레드 관리
        self.thread = None
        
        self.init_ui()
        
        # 초기 데이터 로드 (지연 로드 권장하지만 여기서는 바로 로드)
        # self.load_data() 
        
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # === 1. 툴바 (테이블 선택, 새로고침) ===
        self.create_toolbar(layout)
        
        # === 2. 검색 바 ===
        self.create_search_bar(layout)
        
        # === 3. 데이터 테이블 ===
        self.create_table_section(layout)
        
        # === 4. 페이지네이션 ===
        self.create_pagination_bar(layout)
        
    def create_toolbar(self, parent_layout):
        """상단 툴바"""
        toolbar = QHBoxLayout()
        
        # 테이블 선택
        toolbar.addWidget(QLabel("테이블:"))
        self.table_combo = QComboBox()
        self.table_combo.addItems(list(self.table_ids.keys()))
        self.table_combo.setCurrentText(self.current_table_name)
        self.table_combo.currentTextChanged.connect(self.on_table_changed)
        self.table_combo.setMinimumWidth(200)
        toolbar.addWidget(self.table_combo)
        
        # 레코드 수 표시
        self.count_label = QLabel("총 0건")
        self.count_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.count_label.setStyleSheet("color: #0e639c; margin-left: 10px;")
        toolbar.addWidget(self.count_label)
        
        toolbar.addStretch()
        
        # 로딩 표시
        self.loading_label = QLabel("")
        self.loading_label.setStyleSheet("color: #ff9800; font-weight: bold;")
        toolbar.addWidget(self.loading_label)
        
        # 새로고침 버튼
        refresh_btn = QPushButton("🔄 새로고침")
        refresh_btn.clicked.connect(self.load_data)
        toolbar.addWidget(refresh_btn)
        
        # 엑셀 내보내기 버튼
        export_btn = QPushButton("📥 엑셀 내보내기")
        export_btn.clicked.connect(self.export_to_excel)
        toolbar.addWidget(export_btn)
        
        # 전체 데이터 조회 (팝업)
        full_view_btn = QPushButton("📄 전체 데이터 조회 (새 창)")
        full_view_btn.clicked.connect(self.open_full_view)
        toolbar.addWidget(full_view_btn)
        
        parent_layout.addLayout(toolbar)

    def search_by_sid(self, sid: str):
        """SID로 데이터 검색 (Context-Aware)"""
        # 빈 SID면 무시
        if not sid:
            return
            
        # 테이블을 ChecklistRawData로 변경 (필요 시)
        target_table = "ChecklistRawData"
        if self.current_table_name != target_table:
            self.table_combo.setCurrentText(target_table)
            
        # 검색 필드 설정 - equipment (Link 필드) 사용
        self.search_field = "equipment"  # NocoDB Link 필드명
        self.search_value = sid
        
        # UI 업데이트 (컬럼이 아직 로드되지 않았을 수 있으므로 조건부)
        if self.columns and self.search_field in self.columns:
            self.field_combo.setCurrentText(self.search_field)
        self.search_input.setText(sid)
        
        self.current_page = 1
        self.load_data()
        
    def export_to_excel(self):
        """현재 테이블 데이터를 엑셀로 내보내기"""
        from PySide6.QtWidgets import QFileDialog
        
        # 데이터 확인
        if self.model.rowCount() == 0:
            QMessageBox.warning(self, "내보내기 실패", "내보낼 데이터가 없습니다.")
            return
        
        # 파일 저장 다이얼로그
        default_name = f"{self.current_table_name}_export.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "엑셀 파일 저장", default_name, "Excel Files (*.xlsx)"
        )
        
        if not file_path:
            return
        
        try:
            # 테이블 데이터를 DataFrame으로 변환
            data = []
            for row in range(self.model.rowCount()):
                row_data = {}
                for col, col_name in enumerate(self.columns):
                    item = self.model.item(row, col)
                    row_data[col_name] = item.text() if item else ""
                data.append(row_data)
            
            df = pd.DataFrame(data)
            
            # 엑셀로 저장
            df.to_excel(file_path, index=False, engine='openpyxl')
            
            QMessageBox.information(
                self, "내보내기 완료", 
                f"데이터가 성공적으로 저장되었습니다.\n\n{file_path}"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "내보내기 실패", f"엑셀 저장 중 오류 발생:\n{str(e)}")
        
    def open_full_view(self):
        """전체 데이터 조회 팝업 열기"""
        from PySide6.QtWidgets import QDialog
        
        dialog = QDialog(self)
        dialog.setWindowTitle("📊 전체 데이터 조회")
        dialog.resize(1200, 800)
        
        layout = QVBoxLayout(dialog)
        
        # 새 뷰어 인스턴스 생성
        viewer = DataViewerTab(self.api_client, self.table_ids)
        layout.addWidget(viewer)
        
        dialog.exec()
        
    def create_search_bar(self, parent_layout):
        """검색 바"""
        group = QGroupBox("검색 / 필터")
        layout = QHBoxLayout()
        
        layout.addWidget(QLabel("필드:"))
        self.field_combo = QComboBox()
        self.field_combo.setMinimumWidth(150)
        layout.addWidget(self.field_combo)
        
        layout.addWidget(QLabel("검색어:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("검색어 입력...")
        self.search_input.returnPressed.connect(self.on_search)
        layout.addWidget(self.search_input)
        
        search_btn = QPushButton("🔍 검색")
        search_btn.clicked.connect(self.on_search)
        layout.addWidget(search_btn)
        
        reset_btn = QPushButton("✖ 초기화")
        reset_btn.clicked.connect(self.on_reset_search)
        layout.addWidget(reset_btn)
        
        group.setLayout(layout)
        parent_layout.addWidget(group)
        
    def create_table_section(self, parent_layout):
        """데이터 테이블 섹션"""
        self.table_view = QTableView()
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSelectionBehavior(QTableView.SelectRows)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        
        # 편집 활성화
        self.table_view.setEditTriggers(QTableView.DoubleClicked | QTableView.EditKeyPressed)
        
        self.model = QStandardItemModel()
        self.table_view.setModel(self.model)
        
        # 편집 완료 시 API 호출
        self.model.dataChanged.connect(self.on_data_changed)
        
        parent_layout.addWidget(self.table_view)
        
    def create_pagination_bar(self, parent_layout):
        """페이지네이션 바"""
        layout = QHBoxLayout()
        
        self.prev_btn = QPushButton("◀ 이전")
        self.prev_btn.clicked.connect(self.on_prev_page)
        self.prev_btn.setEnabled(False)
        layout.addWidget(self.prev_btn)
        
        self.page_label = QLabel("1 / 1 페이지")
        self.page_label.setAlignment(Qt.AlignCenter)
        self.page_label.setMinimumWidth(100)
        layout.addWidget(self.page_label)
        
        self.next_btn = QPushButton("다음 ▶")
        self.next_btn.clicked.connect(self.on_next_page)
        self.next_btn.setEnabled(False)
        layout.addWidget(self.next_btn)
        
        layout.addStretch()
        
        layout.addWidget(QLabel("페이지당:"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["25", "50", "100", "200"])
        self.page_size_combo.setCurrentText(str(self.page_size))
        self.page_size_combo.currentTextChanged.connect(self.on_page_size_changed)
        layout.addWidget(self.page_size_combo)
        
        parent_layout.addLayout(layout)
        
    # ==================== 로직 ====================
    
    def on_table_changed(self, table_name):
        """테이블 변경 시"""
        self.current_table_name = table_name
        self.current_table_id = self.table_ids.get(table_name)
        
        # 테이블 ID 유효성 검사
        if not self.current_table_id:
            self.model.blockSignals(True)  # 시그널 차단
            self.model.clear()
            self.model.blockSignals(False)  # 시그널 복원
            self.count_label.setText("테이블 ID 없음")
            return
        
        # 상태 초기화
        self.current_page = 1
        self.search_field = ""
        self.search_value = ""
        self.search_input.clear()
        self.columns = []
        
        # 기존 데이터 클리어 (시그널 차단)
        self.model.blockSignals(True)
        self.model.clear()
        self.model.blockSignals(False)
        self.count_label.setText("로딩 중...")
        
        self.load_data()
        
    def on_search(self):
        """검색 실행"""
        self.search_field = self.field_combo.currentText()
        self.search_value = self.search_input.text().strip()
        self.current_page = 1
        self.load_data()
        
    def on_reset_search(self):
        """검색 초기화"""
        self.search_input.clear()
        self.search_field = ""
        self.search_value = ""
        self.current_page = 1
        self.load_data()
        
    def on_prev_page(self):
        """이전 페이지"""
        if self.current_page > 1:
            self.current_page -= 1
            self.load_data()
            
    def on_next_page(self):
        """다음 페이지"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load_data()
            
    def on_page_size_changed(self, text):
        """페이지 크기 변경"""
        self.page_size = int(text)
        self.current_page = 1
        self.load_data()
        
    def load_data(self):
        """데이터 로드 (스레드 사용)"""
        if not self.current_table_id:
            return
        
        # 이전 스레드가 실행 중이면 정리
        if self.thread is not None:
            try:
                if self.thread.isRunning():
                    self.thread.quit()
                    self.thread.wait(1000)  # 최대 1초 대기
            except RuntimeError:
                pass  # C++ 객체가 이미 삭제된 경우 무시
            self.thread = None
            
        self.set_loading(True)
        
        # 스레드 실행
        self.thread = DataLoadThread(
            self.api_client, 
            self.current_table_id, 
            self.current_page, 
            self.page_size,
            self.search_field,
            self.search_value
        )
        self.thread.data_loaded.connect(self.on_data_loaded)
        self.thread.error_occurred.connect(self.on_error)
        self.thread.finished.connect(self.on_thread_finished)  # 스레드 완료 처리
        self.thread.start()
    
    def on_thread_finished(self):
        """스레드 완료 시 참조 정리"""
        self.thread = None
        
    def on_data_loaded(self, result):
        """데이터 로드 완료 처리"""
        self.set_loading(False)
        
        records = result.get('list', [])
        page_info = result.get('pageInfo', {})
        self.total_records = page_info.get('totalRows', 0)
        self.total_pages = max(page_info.get('totalPage', 1), 1)
        
        # 컬럼 업데이트 (첫 로드거나 변경되었을 때)
        if records:
            # 시스템 컬럼 제외
            new_columns = [k for k in records[0].keys() if not k.startswith('nc_')]
            # ID 컬럼을 맨 앞으로
            if 'Id' in new_columns:
                new_columns.remove('Id')
                new_columns.insert(0, 'Id')
                
            if new_columns != self.columns:
                self.columns = new_columns
                self.update_columns()
        
        # 테이블 데이터 업데이트 (시그널 차단)
        self.model.blockSignals(True)
        self.model.clear()
        
        if self.columns:
            self.model.setHorizontalHeaderLabels(self.columns)
        
        for record in records:
            items = []
            for col in self.columns:
                val = record.get(col)
                item = QStandardItem(str(val) if val is not None else "")
                items.append(item)
            self.model.appendRow(items)
        
        self.model.blockSignals(False)  # 시그널 복원
            
        # UI 상태 업데이트
        if self.total_records == 0:
            self.count_label.setText("데이터 없음")
        else:
            self.count_label.setText(f"총 {self.total_records}건")
            
        self.page_label.setText(f"{self.current_page} / {self.total_pages} 페이지")
        
        self.prev_btn.setEnabled(self.current_page > 1)
        self.next_btn.setEnabled(self.current_page < self.total_pages)
        
    def update_columns(self):
        """컬럼 정보 및 검색 필드 업데이트"""
        self.model.setHorizontalHeaderLabels(self.columns)
        
        # 검색 필드 콤보박스 업데이트
        current_field = self.field_combo.currentText()
        self.field_combo.clear()
        self.field_combo.addItems(self.columns)
        
        if current_field in self.columns:
            self.field_combo.setCurrentText(current_field)
        elif self.columns:
            self.field_combo.setCurrentIndex(0)
            
    def on_error(self, message):
        """에러 처리"""
        self.set_loading(False)
        QMessageBox.warning(self, "오류", f"데이터 로드 실패: {message}")
    
    def on_data_changed(self, top_left, bottom_right, roles):
        """셀 편집 완료 시 API 업데이트"""
        # roles가 없거나 Qt.EditRole이 아니면 무시
        if not roles or Qt.EditRole not in roles:
            return
        
        # 컬럼이 없으면 무시
        if not self.columns:
            return
        
        row = top_left.row()
        col = top_left.column()
        
        # 레코드 ID 가져오기 (첫 번째 컬럼이 Id라고 가정)
        if 'Id' not in self.columns:
            return  # 조용히 무시
            
        id_col_index = self.columns.index('Id')
        record_id_item = self.model.item(row, id_col_index)
        
        if not record_id_item:
            return
        
        try:
            record_id = int(record_id_item.text())
        except (ValueError, AttributeError):
            QMessageBox.warning(self, "오류", "유효하지 않은 레코드 ID입니다.")
            return
        
        # 변경된 필드명과 값
        if col >= len(self.columns):
            return
            
        field_name = self.columns[col]
        edited_item = self.model.item(row, col)
        
        if not edited_item:
            return
            
        new_value = edited_item.text()
        
        # ID 컬럼 편집 방지
        if field_name == 'Id':
            QMessageBox.warning(self, "오류", "ID는 변경할 수 없습니다.")
            self.load_data()  # 원래 값으로 복원
            return
        
        # API 업데이트 호출
        try:
            response = self.api_client.update_record(
                self.current_table_id, 
                record_id, 
                {field_name: new_value}
            )
            
            if response.success:
                self.loading_label.setText("✅ 저장됨")
                # 2초 후 메시지 지우기
                from PySide6.QtCore import QTimer
                QTimer.singleShot(2000, lambda: self.loading_label.setText(""))
            else:
                QMessageBox.warning(self, "저장 실패", f"데이터 저장 실패: {response.error}")
                self.load_data()  # 원래 값으로 복원
        except Exception as e:
            QMessageBox.warning(self, "저장 실패", f"오류 발생: {str(e)}")
            self.load_data()
        
    def set_loading(self, loading):
        """로딩 상태 표시"""
        if loading:
            self.loading_label.setText("⏳ 로딩 중...")
            self.table_view.setEnabled(False)
        else:
            self.loading_label.setText("")
            self.table_view.setEnabled(True)

class DataLoadThread(QThread):
    """데이터 로드 스레드"""
    data_loaded = Signal(dict)
    error_occurred = Signal(str)
    
    def __init__(self, api_client, table_id, page, limit, search_field, search_value):
        super().__init__()
        self.api_client = api_client
        self.table_id = table_id
        self.page = page
        self.limit = limit
        self.search_field = search_field
        self.search_value = search_value
        
    def run(self):
        try:
            offset = (self.page - 1) * self.limit
            where = None
            
            if self.search_field and self.search_value:
                # NocoDB where 구문 (간단한 like 검색)
                where = f"({self.search_field},like,%{self.search_value}%)"
            
            response = self.api_client.get_records(
                self.table_id,
                limit=self.limit,
                offset=offset,
                sort=None,  # 기본 정렬 제거 (테이블별 호환성 문제 방지)
                where=where
            )
            
            if response.success:
                self.data_loaded.emit(response.data)
            else:
                self.error_occurred.emit(response.error or "알 수 없는 오류")
                
        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            print(f"DataLoadThread error: {error_msg}")  # 디버그 출력
            self.error_occurred.emit(str(e))
