"""
Configuration loader for TeamCity Slack Reporter
"""

import os
import yaml
from typing import Dict, List, Any
from dataclasses import dataclass


@dataclass
class BuildConfig:
    """Build configuration data"""
    id: str
    name: str
    branches: List[str]
    group: str


@dataclass
class Config:
    """Application configuration"""
    teamcity_url: str
    teamcity_token: str
    slack_bot_token: str
    slack_channels: List[str]
    report_title: str
    builds: List[BuildConfig]


class ConfigLoader:
    """Load and validate configuration from YAML and environment variables"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_path = config_path
        
    def load(self) -> Config:
        """Load configuration from file and environment"""
        # Load YAML config
        with open(self.config_path, 'r', encoding='utf-8') as f:
            yaml_config = yaml.safe_load(f)
        
        # Get environment variables
        teamcity_url = os.environ.get('TEAMCITY_URL')
        teamcity_token = os.environ.get('TEAMCITY_TOKEN')
        slack_bot_token = os.environ.get('SLACK_BOT_TOKEN')
        
        # Validate required environment variables
        if not teamcity_url:
            raise ValueError("TEAMCITY_URL environment variable is required")
        if not teamcity_token:
            raise ValueError("TEAMCITY_TOKEN environment variable is required")
        if not slack_bot_token:
            raise ValueError("SLACK_BOT_TOKEN environment variable is required")
        
        # Parse builds configuration
        builds = []
        for group_config in yaml_config['teamcity']['builds']:
            group_name = group_config['group']
            for build in group_config['configurations']:
                builds.append(BuildConfig(
                    id=build['id'],
                    name=build['name'],
                    branches=build.get('branches', ['master']),
                    group=group_name
                ))
        
        # Get Slack configuration
        slack_config = yaml_config.get('slack', {})
        slack_channels = slack_config.get('channels', ['#general'])
        report_title = slack_config.get('report_title', 'Daily Build Status Report')
        
        return Config(
            teamcity_url=teamcity_url.rstrip('/'),
            teamcity_token=teamcity_token,
            slack_bot_token=slack_bot_token,
            slack_channels=slack_channels,
            report_title=report_title,
            builds=builds
        )
