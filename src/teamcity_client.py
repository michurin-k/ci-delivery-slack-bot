"""
TeamCity API Client for fetching build information
"""

import requests
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from urllib.parse import quote


@dataclass
class BuildStatus:
    """Build status information"""
    build_id: str
    config_id: str
    config_name: str
    group: str
    status: str
    branch: str
    last_build_date: datetime
    last_success_date: Optional[datetime]
    build_url: str
    build_number: str


class TeamCityClient:
    """TeamCity REST API client"""
    
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        self.logger = logging.getLogger(__name__)
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request to TeamCity API"""
        url = f"{self.base_url}/app/rest/{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"TeamCity API request failed: {e}")
            return None
    
    def get_build_status(self, config_id: str, config_name: str, 
                        group: str, branches: List[str]) -> List[BuildStatus]:
        """Get build status for specified configuration and branches"""
        statuses = []
        
        for branch in branches:
            # Get last build for branch
            branch_locator = f"branch:{branch}" if branch != "master" else "branch:default:any"
            
            # Fetch last build
            endpoint = f"buildTypes/id:{config_id}/builds"
            params = {
                'locator': f'{branch_locator},count:1',
                'fields': 'build(id,number,status,finishDate,branchName,webUrl)'
            }
            
            data = self._make_request(endpoint, params)
            if not data or 'build' not in data or len(data['build']) == 0:
                self.logger.warning(f"No builds found for {config_id} on branch {branch}")
                continue
            
            last_build = data['build'][0]
            
            # Get last successful build
            success_params = {
                'locator': f'{branch_locator},status:SUCCESS,count:1',
                'fields': 'build(finishDate)'
            }
            
            success_data = self._make_request(endpoint, success_params)
            last_success_date = None
            if success_data and 'build' in success_data and len(success_data['build']) > 0:
                success_date_str = success_data['build'][0].get('finishDate')
                if success_date_str:
                    last_success_date = self._parse_date(success_date_str)
            
            # Parse build data
            status = BuildStatus(
                build_id=last_build['id'],
                config_id=config_id,
                config_name=config_name,
                group=group,
                status=last_build['status'],
                branch=last_build.get('branchName', branch),
                last_build_date=self._parse_date(last_build.get('finishDate', '')),
                last_success_date=last_success_date,
                build_url=last_build.get('webUrl', ''),
                build_number=last_build.get('number', 'N/A')
            )
            
            statuses.append(status)
        
        return statuses
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse TeamCity date string"""
        if not date_str:
            return None
        
        try:
            # TeamCity date format: 20231215T143052+0000
            return datetime.strptime(date_str[:15], '%Y%m%dT%H%M%S')
        except (ValueError, IndexError):
            self.logger.warning(f"Failed to parse date: {date_str}")
            return None
    
    def test_connection(self) -> bool:
        """Test connection to TeamCity"""
        data = self._make_request('server')
        if data:
            self.logger.info(f"Connected to TeamCity: {data.get('version', 'Unknown version')}")
            return True
        return False
