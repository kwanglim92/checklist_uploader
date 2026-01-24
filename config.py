"""
NocoDB Checklist Uploader - Configuration Module
설정값 중앙 관리
"""
from dataclasses import dataclass, field
from typing import Dict, Optional
import json
import os


@dataclass
class AppConfig:
    """애플리케이션 설정 클래스"""
    
    # NocoDB API 설정
    BASE_URL: str = "http://10.4.1.141:8003/api/v2"
    API_TOKEN: str = "fkyIVsRDiwZzOj_vhwg_UFFBEWVNCKcET5pacie0"
    BASE_ID: str = "pdb2qjlkujb4bld"
    
    # Table IDs
    TABLE_IDS: Dict[str, str] = field(default_factory=lambda: {
        "Engineers": "mu8lyr6gb7ib5vz",
        "Equipments": "m59x2omec97hpjo",
        "ChecklistRawData": "mefhik2pjcx5tve"
    })
    
    # 장비 구성 필수 필드
    REQUIRED_CONFIG_FIELDS: list = field(default_factory=lambda: [
        'ri', 'xy_scanner', 'head_type', 'mod_vit', 
        'sliding_stage', 'sample_chuck', 'ae'
    ])
    
    # UI 설정
    WINDOW_TITLE: str = "📊 NocoDB Checklist Uploader v2"
    WINDOW_SIZE: str = "1100x950"
    
    # 데이터 뷰어 설정
    DEFAULT_PAGE_SIZE: int = 50
    MAX_PAGE_SIZE: int = 500
    
    # 테이블 표시 설정
    VISIBLE_TABLES: list = field(default_factory=lambda: ['Equipments', 'ChecklistRawData'])
    
    # 테마 설정
    THEME: str = "dark"
    
    @classmethod
    def load_from_file(cls, path: str) -> 'AppConfig':
        """JSON 파일에서 설정 로드"""
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return cls(**data)
            except Exception as e:
                print(f"설정 파일 로드 실패: {e}")
        return cls()
    
    def save_to_file(self, path: str) -> None:
        """JSON 파일로 설정 저장"""
        try:
            data = {
                'BASE_URL': self.BASE_URL,
                'API_TOKEN': self.API_TOKEN,
                'BASE_ID': self.BASE_ID,
                'TABLE_IDS': self.TABLE_IDS,
                'REQUIRED_CONFIG_FIELDS': self.REQUIRED_CONFIG_FIELDS,
                'WINDOW_TITLE': self.WINDOW_TITLE,
                'WINDOW_SIZE': self.WINDOW_SIZE,
                'DEFAULT_PAGE_SIZE': self.DEFAULT_PAGE_SIZE,
                'MAX_PAGE_SIZE': self.MAX_PAGE_SIZE,
                'VISIBLE_TABLES': self.VISIBLE_TABLES,
                'THEME': self.THEME
            }
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"설정 파일 저장 실패: {e}")
    
    def update_token(self, new_token: str) -> None:
        """API 토큰 업데이트"""
        self.API_TOKEN = new_token
    
    def get_table_id(self, table_name: str) -> Optional[str]:
        """테이블 ID 조회"""
        return self.TABLE_IDS.get(table_name)
    
    def get_table_names(self) -> list:
        """사용 가능한 테이블 이름 목록"""
        return list(self.TABLE_IDS.keys())


# 전역 설정 인스턴스 (싱글톤 패턴)
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """전역 설정 인스턴스 반환"""
    global _config
    if _config is None:
        # 기본 설정 파일 경로
        config_path = os.path.join(os.path.dirname(__file__), 'config.json')
        _config = AppConfig.load_from_file(config_path)
    return _config


def reset_config() -> None:
    """설정 초기화 (테스트용)"""
    global _config
    _config = None
