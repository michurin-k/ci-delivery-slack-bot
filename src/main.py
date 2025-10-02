#!/usr/bin/env python
"""
Main entry point for TeamCity Slack Reporter with Asana integration
"""

import os
import sys
import logging
from typing import List, Dict, Any
import yaml

from slack_reporter import SlackReporter
from teamcity_client import TeamCityClient, BuildStatus
from asana_client import AsanaClient, AsanaReportFormatter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {config_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML configuration: {e}")
        sys.exit(1)


def get_teamcity_statuses(config: Dict[str, Any]) -> List[BuildStatus]:
    """Fetch build statuses from TeamCity"""
    teamcity_url = os.getenv('TEAMCITY_URL')
    teamcity_token = os.getenv('TEAMCITY_TOKEN')
    
    if not teamcity_url or not teamcity_token:
        logger.error("TEAMCITY_URL and TEAMCITY_TOKEN environment variables are required")
        sys.exit(1)
    
    client = TeamCityClient(teamcity_url, teamcity_token)
    statuses = []
    
    for group in config['teamcity']['builds']:
        group_name = group['group']
        for build_config in group['configurations']:
            for branch in build_config['branches']:
                status = client.get_build_status(
                    build_config['id'],
                    branch,
                    build_config['name'],
                    group_name
                )
                if status:
                    statuses.append(status)
    
    return statuses


def get_asana_stats(config: Dict[str, Any]):
    """Fetch statistics from Asana if enabled"""
    asana_config = config.get('asana', {})
    
    if not asana_config.get('enabled', False):
        logger.info("Asana integration is disabled")
        return None, None, None
    
    asana_token = os.getenv('ASANA_TOKEN')
    if not asana_token:
        logger.warning("ASANA_TOKEN not set, skipping Asana integration")
        return None, None, None
    
    try:
        client = AsanaClient(asana_token)
        
        # Test connection
        if not client.test_connection():
            logger.error("Failed to connect to Asana")
            return None, None, None
        
        # Get project statistics
        project_gid = asana_config['project_gid']
        exclude_completed = asana_config.get('exclude_completed', True)
        
        logger.info(f"Fetching Asana tasks from project {project_gid}")
        stats = client.get_project_stats(project_gid, exclude_completed)
        
        if stats:
            logger.info(f"Retrieved {stats.total_tasks} tasks from Asana")
            logger.info(f"Found {stats.stale_tasks} stale tasks and {stats.overdue_tasks} overdue tasks")
        
        return stats, asana_config.get('project_name', 'Asana Project'), asana_config.get('section_to_build_mapping', {})
        
    except Exception as e:
        logger.error(f"Error fetching Asana data: {e}")
        return None, None, None


def main():
    """Main entry point"""
    logger.info("Starting TeamCity Slack Reporter with Asana Integration")
    
    # Load configuration
    config = load_config()
    
    # Get Slack token
    slack_token = os.getenv('SLACK_BOT_TOKEN')
    if not slack_token:
        logger.error("SLACK_BOT_TOKEN environment variable is required")
        sys.exit(1)
    
    # Fetch TeamCity statuses
    logger.info("Fetching TeamCity build statuses...")
    teamcity_statuses = get_teamcity_statuses(config)
    logger.info(f"Retrieved {len(teamcity_statuses)} build statuses from TeamCity")
    
    # Fetch Asana statistics
    logger.info("Fetching Asana task statistics...")
    asana_stats, asana_project_name, section_mapping = get_asana_stats(config)
    
    # Create Slack reporter
    slack_reporter = SlackReporter(slack_token)
    
    # Test Slack connection
    if not slack_reporter.test_connection():
        logger.error("Failed to connect to Slack")
        sys.exit(1)
    
    # Send report
    channels = config['slack']['channels']
    report_title = config['slack']['report_title']
    
    logger.info(f"Sending report to channels: {channels}")
    success = slack_reporter.send_report(
        teamcity_statuses, 
        channels, 
        report_title,
        asana_stats,
        asana_project_name,
        section_mapping
    )
    
    if success:
        logger.info("Report sent successfully")
    else:
        logger.error("Failed to send report to some channels")
        sys.exit(1)


if __name__ == "__main__":
    main()
