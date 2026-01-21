"""
NocoDB Data Viewer Module
데이터 조회 팝업 창 (Threading, 검색, 페이지네이션, 테이블 전환)
"""
import tkinter as tk
from tkinter import ttk, messagebox
import threading
from typing import Optional, List, Dict, Callable


class NocoDBViewer:
    """NocoDB 데이터 뷰어 (Toplevel 팝업 창)"""
    
    def __init__(
        self,
        parent: tk.Tk,
        api_client,  # NocoDBClient
        table_id: str,
        table_name: str,
        available_tables: Dict[str, str],  # {table_name: table_id}
        on_close: Optional[Callable] = None
    ):
        """
        Args:
            parent: 부모 윈도우
            api_client: NocoDBClient 인스턴스
            table_id: 현재 테이블 ID
            table_name: 현재 테이블 이름
            available_tables: 전환 가능한 테이블 목록
            on_close: 창 닫힐 때 콜백
        """
        self.parent = parent
        self.api_client = api_client
        self.table_id = table_id
        self.table_name = table_name
        self.available_tables = available_tables
        self.on_close = on_close
        
        # 페이지네이션 상태
        self.current_page = 1
        self.page_size = 50
        self.total_records = 0
        self.total_pages = 1
        
        # 검색 상태
        self.search_field = ""
        self.search_value = ""
        
        # 컬럼 정보
        self.columns: List[str] = []
        
        # UI 생성
        self._create_window()
        self._setup_ui()
        
        # 초기 데이터 로드
        self.fetch_data()
    
    def _create_window(self):
        """Toplevel 창 생성"""
        self.window = tk.Toplevel(self.parent)
        self.window.title(f"📊 NocoDB Viewer - {self.table_name}")
        self.window.geometry("1400x750")
        self.window.minsize(800, 500)
        
        # 창 닫힘 이벤트
        self.window.protocol("WM_DELETE_WINDOW", self._on_window_close)
    
    def _setup_ui(self):
        """전체 UI 구성"""
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 1. 상단 툴바
        self._create_toolbar(main_frame)
        
        # 2. 검색 바
        self._create_search_bar(main_frame)
        
        # 3. 데이터 테이블 (Treeview)
        self._create_treeview(main_frame)
        
        # 4. 하단 페이지네이션 + 닫기 버튼
        self._create_bottom_bar(main_frame)
    
    def _create_toolbar(self, parent):
        """상단 툴바"""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # 왼쪽: 테이블 선택 + 레코드 개수
        left_frame = ttk.Frame(toolbar)
        left_frame.pack(side=tk.LEFT)
        
        ttk.Label(left_frame, text="테이블:", font=('Helvetica', 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        self.table_combo = ttk.Combobox(
            left_frame, 
            values=list(self.available_tables.keys()),
            state='readonly',
            width=20
        )
        self.table_combo.set(self.table_name)
        self.table_combo.pack(side=tk.LEFT, padx=(0, 15))
        self.table_combo.bind('<<ComboboxSelected>>', self._on_table_change)
        
        self.count_label = ttk.Label(
            left_frame, 
            text="총 0건", 
            font=('Helvetica', 11, 'bold')
        )
        self.count_label.pack(side=tk.LEFT, padx=10)
        
        # 오른쪽: 새로고침 버튼 + 로딩 표시
        right_frame = ttk.Frame(toolbar)
        right_frame.pack(side=tk.RIGHT)
        
        self.loading_label = ttk.Label(right_frame, text="", foreground="blue")
        self.loading_label.pack(side=tk.LEFT, padx=10)
        
        self.refresh_btn = ttk.Button(
            right_frame, 
            text="🔄 새로고침", 
            command=self.fetch_data,
            width=12
        )
        self.refresh_btn.pack(side=tk.LEFT)
    
    def _create_search_bar(self, parent):
        """검색 바"""
        search_frame = ttk.LabelFrame(parent, text="검색 / 필터", padding="5")
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        inner = ttk.Frame(search_frame)
        inner.pack(fill=tk.X)
        
        # 필드 선택
        ttk.Label(inner, text="필드:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.field_combo = ttk.Combobox(inner, state='readonly', width=15)
        self.field_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        # 검색어 입력
        ttk.Label(inner, text="검색어:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_entry = ttk.Entry(inner, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 10))
        self.search_entry.bind('<Return>', lambda e: self._apply_search())
        
        # 버튼들
        ttk.Button(inner, text="🔍 검색", command=self._apply_search, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(inner, text="✖ 초기화", command=self._clear_search, width=10).pack(side=tk.LEFT, padx=2)
    
    def _create_treeview(self, parent):
        """Treeview 테이블 + 스크롤바"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # 수직 스크롤바
        vsb = ttk.Scrollbar(tree_frame, orient="vertical")
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 수평 스크롤바
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal")
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview
        self.tree = ttk.Treeview(
            tree_frame,
            show='headings',
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)
    
    def _create_bottom_bar(self, parent):
        """하단 페이지네이션 + 버튼"""
        bottom = ttk.Frame(parent)
        bottom.pack(fill=tk.X, pady=(10, 0))
        
        # 왼쪽: 페이지네이션
        page_frame = ttk.Frame(bottom)
        page_frame.pack(side=tk.LEFT)
        
        self.prev_btn = ttk.Button(
            page_frame, text="◀ 이전", 
            command=self._prev_page, width=10
        )
        self.prev_btn.pack(side=tk.LEFT, padx=2)
        
        self.page_label = ttk.Label(
            page_frame, 
            text="1 / 1 페이지", 
            font=('Helvetica', 10)
        )
        self.page_label.pack(side=tk.LEFT, padx=10)
        
        self.next_btn = ttk.Button(
            page_frame, text="다음 ▶", 
            command=self._next_page, width=10
        )
        self.next_btn.pack(side=tk.LEFT, padx=2)
        
        # 페이지 크기 선택
        ttk.Label(page_frame, text="  |  페이지당:").pack(side=tk.LEFT, padx=(20, 5))
        
        self.pagesize_combo = ttk.Combobox(
            page_frame, 
            values=["25", "50", "100", "200"],
            state='readonly',
            width=6
        )
        self.pagesize_combo.set(str(self.page_size))
        self.pagesize_combo.pack(side=tk.LEFT)
        self.pagesize_combo.bind('<<ComboboxSelected>>', self._on_pagesize_change)
        
        # 오른쪽: 닫기 버튼
        ttk.Button(
            bottom, text="닫기", 
            command=self._on_window_close, width=12
        ).pack(side=tk.RIGHT, padx=5)
    
    # ========== 데이터 로드 (Threading) ==========
    
    def fetch_data(self):
        """데이터 조회 시작 (스레드)"""
        self._set_loading(True)
        
        thread = threading.Thread(target=self._fetch_thread, daemon=True)
        thread.start()
    
    def _fetch_thread(self):
        """백그라운드 데이터 조회"""
        try:
            # 검색 조건 생성
            where = None
            if self.search_field and self.search_value:
                where = f"({self.search_field},like,%{self.search_value}%)"
            
            # 레코드 개수 조회
            count_response = self.api_client.get_record_count(self.table_id, where=where)
            if count_response.success and count_response.data:
                self.total_records = count_response.data.get('count', 0)
            else:
                self.total_records = 0
            
            # 페이지 계산
            self.total_pages = max(1, (self.total_records + self.page_size - 1) // self.page_size)
            if self.current_page > self.total_pages:
                self.current_page = self.total_pages
            
            # 레코드 조회
            offset = (self.current_page - 1) * self.page_size
            response = self.api_client.get_records(
                self.table_id,
                limit=self.page_size,
                offset=offset,
                sort="Id",
                where=where
            )
            
            if response.success:
                records = response.data.get('list', [])
                # 메인 스레드에서 UI 업데이트
                self.window.after(0, lambda: self._update_ui(records))
            else:
                self.window.after(0, lambda: self._show_error(response.error or "데이터 조회 실패"))
                
        except Exception as e:
            self.window.after(0, lambda: self._show_error(str(e)))
    
    def _update_ui(self, records: List[Dict]):
        """UI 업데이트 (메인 스레드)"""
        # 로딩 해제
        self._set_loading(False)
        
        # 컬럼 설정 (첫 레코드 기준 또는 API 메타)
        if records:
            new_columns = [k for k in records[0].keys() if not k.startswith('nc_')]
        else:
            # 빈 경우 테이블 메타에서 컬럼 조회
            cols = self.api_client.get_table_columns(self.table_id)
            new_columns = ['Id'] + [c['title'] for c in cols]
        
        # 컬럼 변경 시 Treeview 재구성
        if new_columns != self.columns:
            self.columns = new_columns
            self._setup_columns()
        
        # 검색 필드 콤보박스 업데이트
        self.field_combo['values'] = self.columns
        if not self.field_combo.get() and self.columns:
            self.field_combo.set(self.columns[0])
        
        # 기존 데이터 삭제
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 새 데이터 삽입
        for record in records:
            values = []
            for col in self.columns:
                val = record.get(col)
                # None 안전 변환
                values.append(str(val) if val is not None else "")
            self.tree.insert('', 'end', values=values)
        
        # 상태 업데이트
        self.count_label.config(text=f"총 {self.total_records}건")
        self.page_label.config(text=f"{self.current_page} / {self.total_pages} 페이지")
        
        # 페이지네이션 버튼 상태
        self.prev_btn.config(state='normal' if self.current_page > 1 else 'disabled')
        self.next_btn.config(state='normal' if self.current_page < self.total_pages else 'disabled')
    
    def _setup_columns(self):
        """Treeview 컬럼 설정"""
        self.tree['columns'] = self.columns
        
        for col in self.columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_column(c))
            width = 60 if col == 'Id' else 120
            self.tree.column(col, width=width, minwidth=50, anchor='w')
    
    def _sort_column(self, col):
        """컬럼 클릭 시 정렬 (TODO: 서버사이드 정렬)"""
        pass  # 향후 구현
    
    # ========== 검색 ==========
    
    def _apply_search(self):
        """검색 적용"""
        self.search_field = self.field_combo.get()
        self.search_value = self.search_entry.get().strip()
        self.current_page = 1
        self.fetch_data()
    
    def _clear_search(self):
        """검색 초기화"""
        self.search_entry.delete(0, tk.END)
        self.search_field = ""
        self.search_value = ""
        self.current_page = 1
        self.fetch_data()
    
    # ========== 페이지네이션 ==========
    
    def _prev_page(self):
        """이전 페이지"""
        if self.current_page > 1:
            self.current_page -= 1
            self.fetch_data()
    
    def _next_page(self):
        """다음 페이지"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.fetch_data()
    
    def _on_pagesize_change(self, event):
        """페이지 크기 변경"""
        self.page_size = int(self.pagesize_combo.get())
        self.current_page = 1
        self.fetch_data()
    
    # ========== 테이블 전환 ==========
    
    def _on_table_change(self, event):
        """테이블 전환"""
        new_table = self.table_combo.get()
        if new_table != self.table_name:
            self.table_name = new_table
            self.table_id = self.available_tables[new_table]
            self.current_page = 1
            self.search_field = ""
            self.search_value = ""
            self.search_entry.delete(0, tk.END)
            self.columns = []  # 컬럼 리셋
            self.window.title(f"📊 NocoDB Viewer - {self.table_name}")
            self.fetch_data()
    
    # ========== 유틸리티 ==========
    
    def _set_loading(self, loading: bool):
        """로딩 상태 표시"""
        if loading:
            self.loading_label.config(text="⏳ 로딩 중...")
            self.refresh_btn.config(state='disabled')
        else:
            self.loading_label.config(text="")
            self.refresh_btn.config(state='normal')
    
    def _show_error(self, message: str):
        """에러 메시지 표시"""
        self._set_loading(False)
        messagebox.showerror("오류", message, parent=self.window)
    
    def _on_window_close(self):
        """창 닫기"""
        if self.on_close:
            self.on_close()
        self.window.destroy()
