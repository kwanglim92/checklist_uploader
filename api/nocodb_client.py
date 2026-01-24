"""
NocoDB API Client Module
NocoDB REST API 통신 로직
"""
import requests
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class APIResponse:
    """API 응답 래퍼"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    status_code: int = 0


class NocoDBClient:
    """NocoDB REST API 클라이언트"""
    
    def __init__(self, base_url: str, api_token: str):
        """
        Args:
            base_url: NocoDB API 기본 URL (e.g., http://localhost:8080/api/v2)
            api_token: xc-token 인증 토큰
        """
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self._headers = {"xc-token": api_token}
    
    def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> APIResponse:
        """HTTP 요청 실행"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self._headers,
                params=params,
                json=json_data,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                return APIResponse(
                    success=True,
                    data=response.json(),
                    status_code=response.status_code
                )
            else:
                return APIResponse(
                    success=False,
                    error=response.text,
                    status_code=response.status_code
                )
                
        except requests.exceptions.Timeout:
            return APIResponse(success=False, error="요청 시간 초과")
        except requests.exceptions.ConnectionError:
            return APIResponse(success=False, error="서버에 연결할 수 없습니다")
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    # ========== Records API ==========
    
    def get_records(
        self,
        table_id: str,
        limit: int = 50,
        offset: int = 0,
        sort: Optional[str] = None,
        where: Optional[str] = None,
        fields: Optional[List[str]] = None
    ) -> APIResponse:
        """
        테이블 레코드 조회
        
        Args:
            table_id: 테이블 ID
            limit: 조회할 레코드 수 (기본 50)
            offset: 건너뛸 레코드 수 (페이지네이션용)
            sort: 정렬 기준 (e.g., "Id" or "-Id" for desc)
            where: 필터 조건 (NocoDB where syntax)
            fields: 조회할 필드 목록
        
        Returns:
            APIResponse with data containing 'list' and 'pageInfo'
        """
        params = {
            "limit": limit,
            "offset": offset
        }
        
        if sort:
            params["sort"] = sort
        if where:
            params["where"] = where
        if fields:
            params["fields"] = ",".join(fields)
        
        return self._make_request(
            "GET",
            f"tables/{table_id}/records",
            params=params
        )
    
    def get_record_count(self, table_id: str, where: Optional[str] = None) -> APIResponse:
        """테이블 레코드 총 개수 조회"""
        params = {}
        if where:
            params["where"] = where
        
        return self._make_request(
            "GET",
            f"tables/{table_id}/records/count",
            params=params
        )
    
    def create_record(self, table_id: str, data: Dict) -> APIResponse:
        """레코드 생성"""
        return self._make_request(
            "POST",
            f"tables/{table_id}/records",
            json_data=data
        )
    
    def update_record(self, table_id: str, record_id: int, data: Dict) -> APIResponse:
        """레코드 수정"""
        return self._make_request(
            "PATCH",
            f"tables/{table_id}/records",
            json_data={"Id": record_id, **data}
        )
    
    def delete_record(self, table_id: str, record_id: int) -> APIResponse:
        """레코드 삭제"""
        return self._make_request(
            "DELETE",
            f"tables/{table_id}/records",
            json_data={"Id": record_id}
        )
    
    # ========== Meta API ==========
    
    def get_table_meta(self, table_id: str) -> APIResponse:
        """테이블 메타데이터 (컬럼 정보) 조회"""
        return self._make_request(
            "GET",
            f"meta/tables/{table_id}"
        )
    
    def get_table_columns(self, table_id: str) -> List[Dict]:
        """
        테이블 컬럼 정보 추출
        
        Returns:
            컬럼 정보 리스트 [{'title': str, 'type': str, 'options': list}, ...]
        """
        response = self.get_table_meta(table_id)
        
        if not response.success:
            return []
        
        columns = response.data.get('columns', [])
        result = []
        
        for col in columns:
            col_info = {
                'title': col.get('title'),
                'type': col.get('uidt'),
                'options': []
            }
            
            # SingleSelect 옵션 추출
            if col.get('uidt') == 'SingleSelect':
                col_options = col.get('colOptions', {})
                col_info['options'] = [
                    opt.get('title') 
                    for opt in col_options.get('options', [])
                ]
            
            # 시스템 컬럼 제외
            if col_info['title'] not in ['Id', 'CreatedAt', 'UpdatedAt', 'nc_']:
                result.append(col_info)
        
        return result
    
    # ========== Search / Filter Helpers ==========
    
    def search_records(
        self,
        table_id: str,
        search_field: str,
        search_value: str,
        limit: int = 50,
        offset: int = 0
    ) -> APIResponse:
        """
        필드별 검색 (like 검색)
        
        Args:
            search_field: 검색할 필드명
            search_value: 검색어
        """
        where = f"({search_field},like,{search_value})"
        return self.get_records(table_id, limit=limit, offset=offset, where=where)
    
    def check_duplicate(
        self,
        table_id: str,
        field: str,
        value: str
    ) -> bool:
        """특정 필드값 중복 여부 확인"""
        where = f"({field},eq,{value})"
        response = self.get_records(table_id, limit=1, where=where, fields=[field])
        
        if response.success and response.data:
            records = response.data.get('list', [])
            return len(records) > 0
        
        return False
    
    # ========== Utility ==========
    
    def test_connection(self) -> bool:
        """API 연결 테스트"""
        try:
            response = requests.get(
                f"{self.base_url}/meta/bases",
                headers=self._headers,
                timeout=10
            )
            return response.status_code == 200
        except:
            return False
    
    def update_token(self, new_token: str) -> None:
        """API 토큰 업데이트"""
        self.api_token = new_token
        self._headers = {"xc-token": new_token}

    # ========== SID Workflow Helpers ==========

    def get_equipment_by_sid(self, table_id: str, sid: str) -> APIResponse:
        """
        SID로 장비 정보 조회
        """
        try:
            # where 파라미터: (Field,eq,Value)
            where_clause = f"(sid,eq,{sid})"
            return self.get_records(table_id, where=where_clause, limit=1)
        except Exception as e:
            return APIResponse(success=False, error=str(e))
