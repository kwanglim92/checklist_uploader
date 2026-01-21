"""
Table Selector Dialog
테이블 선택 다이얼로그
"""
import tkinter as tk
from tkinter import ttk
from typing import Dict, Optional, Callable


class TableSelectorDialog:
    """테이블 선택 다이얼로그"""
    
    def __init__(
        self,
        parent: tk.Tk,
        available_tables: Dict[str, str],  # {table_name: table_id}
        on_select: Callable[[str, str], None],  # callback(table_name, table_id)
        title: str = "테이블 선택"
    ):
        """
        Args:
            parent: 부모 윈도우
            available_tables: 선택 가능한 테이블 목록
            on_select: 선택 완료 시 콜백 (table_name, table_id)
            title: 다이얼로그 제목
        """
        self.parent = parent
        self.available_tables = available_tables
        self.on_select = on_select
        self.selected_table: Optional[str] = None
        
        self._create_dialog(title)
    
    def _create_dialog(self, title: str):
        """다이얼로그 생성"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(title)
        self.dialog.geometry("400x250")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 중앙 정렬
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (250 // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """UI 구성"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 제목
        ttk.Label(
            main_frame,
            text="조회할 테이블을 선택하세요:",
            font=('Helvetica', 12, 'bold')
        ).pack(pady=(0, 20))
        
        # 테이블 버튼들
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)
        
        for table_name in self.available_tables.keys():
            icon = self._get_table_icon(table_name)
            btn = ttk.Button(
                button_frame,
                text=f"{icon} {table_name}",
                command=lambda t=table_name: self._select_table(t),
                width=25
            )
            btn.pack(pady=5)
        
        # 취소 버튼
        ttk.Button(
            main_frame,
            text="취소",
            command=self.dialog.destroy,
            width=15
        ).pack(pady=(20, 0))
    
    def _get_table_icon(self, table_name: str) -> str:
        """테이블별 아이콘"""
        icons = {
            'Equipments': '📋',
            'ChecklistRawData': '📊',
            'Engineers': '👷'
        }
        return icons.get(table_name, '📁')
    
    def _select_table(self, table_name: str):
        """테이블 선택"""
        table_id = self.available_tables[table_name]
        self.dialog.destroy()
        self.on_select(table_name, table_id)
