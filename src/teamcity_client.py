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
    last_build_date: Optional[datetime]
    last_success_date: Optional[datetime]
    build_url: str
    build_number: str
    # Additional info about builds on other branches
    has_recent_builds_other_branch: bool = False
    latest_other_branch: Optional[str] = None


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
    
    def _fix_build_url(self, url: str) -> str:
        """Fix build URL to use the correct domain"""
        # Replace teamcity.playrix.com with the domain from base_url
        if url and 'teamcity.playrix.com' in url:
            # Extract domain from base_url (e.g., https://teamcity.local.playrix.com)
            from urllib.parse import urlparse
            parsed = urlparse(self.base_url)
            correct_domain = f"{parsed.scheme}://{parsed.netloc}"
            url = url.replace('https://teamcity.playrix.com', correct_domain)
        return url
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request to TeamCity API"""
        url = f"{self.base_url}/app/rest/{endpoint}"
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            result = response.json()
            # Log the request for debugging
            if self.logger.isEnabledFor(logging.DEBUG):
                self.logger.debug(f"Request: {url} with params: {params}")
                self.logger.debug(f"Response: {result}")
            return result
        except requests.exceptions.RequestException as e:
            self.logger.error(f"TeamCity API request failed: {e}")
            return None
    
    def get_build_status(self, config_id: str, branch: str, config_name: str, group: str) -> Optional[BuildStatus]:
        """Get build status for specified configuration and branch"""
        
        # Get last build for branch (ANY status, not just successful)
        branch_locator = f"branch:{branch}" if branch != "master" else "branch:default:any"
        
        # Fetch last build with ANY status for the specified branch
        endpoint = f"buildTypes/id:{config_id}/builds"
        params = {
            'locator': f'{branch_locator},defaultFilter:false,count:1',  # IMPORTANT: defaultFilter:false to include canceled/failed builds
            'fields': 'build(id,number,status,finishDate,branchName,webUrl)'
        }
        
        data = self._make_request(endpoint, params)
        
        # Check if there are recent builds on other branches
        has_recent_other = False
        latest_other_branch = None
        
        # Get the most recent build regardless of branch
        recent_params = {
            'locator': 'defaultFilter:false,count:1',
            'fields': 'build(id,number,status,finishDate,branchName,webUrl)'
        }
        recent_data = self._make_request(endpoint, recent_params)
        
        if recent_data and 'build' in recent_data and len(recent_data['build']) > 0:
            recent_build = recent_data['build'][0]
            recent_branch = recent_build.get('branchName', 'master')
            
            # Check if the most recent build is on a different branch
            if recent_branch != branch:
                has_recent_other = True
                latest_other_branch = recent_branch
        
        # If no builds found for the specified branch
        if not data or 'build' not in data or len(data['build']) == 0:
            self.logger.warning(f"No builds found for {config_id} on branch {branch}")
            
            # Return a status with NO_BUILDS indicator
            return BuildStatus(
                build_id="none",
                config_id=config_id,
                config_name=config_name,
                group=group,
                status="NO_BUILDS",
                branch=branch,
                last_build_date=None,
                last_success_date=None,
                build_url=f"{self.base_url}/buildConfiguration/{config_id}",
                build_number="N/A",
                has_recent_builds_other_branch=has_recent_other,
                latest_other_branch=latest_other_branch
            )
        
        last_build = data['build'][0]
        
        # Get last successful build for the branch
        success_params = {
            'locator': f'{branch_locator},status:SUCCESS,defaultFilter:false,count:1',
            'fields': 'build(finishDate)'
        }
        
        success_data = self._make_request(endpoint, success_params)
        last_success_date = None
        if success_data and 'build' in success_data and len(success_data['build']) > 0:
            success_date_str = success_data['build'][0].get('finishDate')
            if success_date_str:
                last_success_date = self._parse_date(success_date_str)
        
        # Parse build data
        build_url = last_build.get('webUrl', f"{self.base_url}/buildConfiguration/{config_id}")
        build_url = self._fix_build_url(build_url)
        
        return BuildStatus(
            build_id=last_build['id'],
            config_id=config_id,
            config_name=config_name,
            group=group,
            status=last_build.get('status', 'UNKNOWN'),
            branch=last_build.get('branchName', branch),
            last_build_date=self._parse_date(last_build.get('finishDate', '')),
            last_success_date=last_success_date,
            build_url=build_url,
            build_number=last_build.get('number', 'N/A'),
            has_recent_builds_other_branch=has_recent_other,
            latest_other_branch=latest_other_branch
        )
    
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
