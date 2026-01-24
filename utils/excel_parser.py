"""
Excel Parser Module
Industrial Check List Excel 파일 파싱
"""
import pandas as pd
from datetime import datetime
from typing import Dict, Tuple
from pathlib import Path


class ChecklistExcelParser:
    """Industrial Check List Excel 파일 파서"""
    
    def __init__(self, filepath: str):
        """
        Args:
            filepath: Excel 파일 경로
        """
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {filepath}")
    
    def parse(self) -> Tuple[Dict, pd.DataFrame]:
        """
        Excel 파일 전체 파싱
        
        Returns:
            (equipment_info, measurement_data) 튜플
            - equipment_info: 장비 정보 딕셔너리
            - measurement_data: 측정 데이터 DataFrame
        """
        equipment_info = self.parse_equipment_info()
        measurement_data = self.parse_measurement_data(equipment_info.get('model', ''))
        
        return equipment_info, measurement_data
    
    def parse_equipment_info(self) -> Dict:
        """
        'Last' 시트에서 장비 정보 추출
        
        Returns:
            장비 정보 딕셔너리
        """
        df_last = pd.read_excel(self.filepath, sheet_name='Last', header=None)
        
        equip_info = {}
        
        # checklist_version 추출
        equip_info['checklist_version'] = self._extract_checklist_version(df_last)
        
        # 고정 위치 필드 추출
        equip_info['model'] = self._safe_extract(df_last, 21, 11)
        equip_info['sid'] = self._safe_extract(df_last, 24, 11)
        equip_info['end_date'] = self._extract_date(df_last, 30, 11)
        equip_info['end_user'] = self._safe_extract(df_last, 33, 11)
        equip_info['production_engineer'] = self._safe_extract(df_last, 36, 11)
        equip_info['qc_engineer'] = self._safe_extract(df_last, 39, 11)
        
        return equip_info
    
    def parse_measurement_data(self, model_sheet_name: str) -> pd.DataFrame:
        """
        모델 시트에서 측정 데이터 추출
        
        Args:
            model_sheet_name: 모델 시트 이름
        
        Returns:
            측정 데이터 DataFrame
        """
        if not model_sheet_name:
            return pd.DataFrame()
        
        try:
            excel_file = pd.ExcelFile(self.filepath)
            
            if model_sheet_name not in excel_file.sheet_names:
                return pd.DataFrame()
            
            df_data = pd.read_excel(self.filepath, sheet_name=model_sheet_name)
            
            # Measurement가 있는 행만 추출
            df_filtered = df_data[df_data.get('Measurement', pd.Series()).notna()]
            
            return df_filtered
            
        except Exception:
            return pd.DataFrame()
    
    def get_measurement_stats(self, df: pd.DataFrame) -> Dict:
        """
        측정 데이터 통계 정보
        
        Args:
            df: 측정 데이터 DataFrame
        
        Returns:
            통계 정보 딕셔너리
        """
        if df.empty:
            return {'total_count': 0, 'trend_count': 0}
        
        total_count = len(df)
        trend_count = len(df[df.get('Trend', pd.Series()).notna()])
        
        return {
            'total_count': total_count,
            'trend_count': trend_count
        }
    
    # ========== Private Helper Methods ==========
    
    def _extract_checklist_version(self, df: pd.DataFrame) -> str:
        """
        Checklist 버전 추출
        
        Args:
            df: Last 시트 DataFrame
        
        Returns:
            버전 문자열 (예: "3.21.1")
        """
        for row_idx in range(min(5, len(df))):
            for col_idx in range(min(15, len(df.columns))):
                cell_value = df.iloc[row_idx, col_idx]
                if pd.notna(cell_value) and 'Industrial Check List' in str(cell_value):
                    version_str = str(cell_value).strip()
                    if 'v' in version_str:
                        return version_str.split('v')[-1].strip()
        return 'N/A'
    
    def _safe_extract(self, df: pd.DataFrame, row: int, col: int) -> str:
        """
        안전한 셀 값 추출
        
        Args:
            df: DataFrame
            row: 행 인덱스
            col: 열 인덱스
        
        Returns:
            추출된 문자열 값
        """
        if len(df) > row and len(df.columns) > col and pd.notna(df.iloc[row, col]):
            return str(df.iloc[row, col]).strip()
        return ''
    
    def _extract_date(self, df: pd.DataFrame, row: int, col: int) -> str:
        """
        날짜 값 추출 및 포맷팅
        
        Args:
            df: DataFrame
            row: 행 인덱스
            col: 열 인덱스
        
        Returns:
            날짜 문자열 (YYYY-MM-DD)
        """
        if len(df) > row and len(df.columns) > col and pd.notna(df.iloc[row, col]):
            date_val = df.iloc[row, col]
            if isinstance(date_val, (datetime, pd.Timestamp)):
                return date_val.strftime('%Y-%m-%d')
            else:
                return str(date_val)
        return ''


# ========== Convenience Functions ==========

def parse_checklist_excel(filepath: str) -> Tuple[Dict, pd.DataFrame]:
    """
    Checklist Excel 파일 파싱 (편의 함수)
    
    Args:
        filepath: Excel 파일 경로
    
    Returns:
        (equipment_info, measurement_data) 튜플
    """
    parser = ChecklistExcelParser(filepath)
    return parser.parse()
