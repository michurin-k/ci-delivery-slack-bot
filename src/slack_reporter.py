"""
Slack reporter for sending formatted build status reports
"""

import logging
from datetime import datetime
from typing import List, Dict, Any
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from teamcity_client import BuildStatus


class SlackReporter:
    """Format and send build status reports to Slack"""
    
    def __init__(self, bot_token: str):
        self.client = WebClient(token=bot_token)
        self.logger = logging.getLogger(__name__)
    
    def send_report(self, statuses: List[BuildStatus], channels: List[str], 
                   report_title: str) -> bool:
        """Send formatted report to Slack channels"""
        blocks = self._create_report_blocks(statuses, report_title)
        
        success = True
        for channel in channels:
            try:
                response = self.client.chat_postMessage(
                    channel=channel,
                    blocks=blocks,
                    text=report_title  # Fallback text
                )
                self.logger.info(f"Report sent to {channel}")
            except SlackApiError as e:
                self.logger.error(f"Failed to send to {channel}: {e.response['error']}")
                success = False
        
        return success
    
    def _create_report_blocks(self, statuses: List[BuildStatus], 
                              report_title: str) -> List[Dict[str, Any]]:
        """Create Slack Block Kit blocks for the report"""
        blocks = []
        
        # Header
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"📊 {report_title}",
                "emoji": True
            }
        })
        
        # Report timestamp
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"_Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_"
                }
            ]
        })
        
        # Group builds by group
        grouped = {}
        for status in statuses:
            if status.group not in grouped:
                grouped[status.group] = []
            grouped[status.group].append(status)
        
        # Add each group
        for group_name, group_statuses in grouped.items():
            # Group divider
            blocks.append({"type": "divider"})
            
            # Group header
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{group_name}*"
                }
            })
            
            # Build statuses
            for status in group_statuses:
                blocks.append(self._create_build_block(status))
        
        # Footer
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "🤖 _Automated TeamCity Reporter_"
                }
            ]
        })
        
        return blocks
    
    def _create_build_block(self, status: BuildStatus) -> Dict[str, Any]:
        """Create a block for a single build status"""
        # Choose status emoji
        status_emoji = self._get_status_emoji(status.status)
        
        # Format dates
        last_build = self._format_date(status.last_build_date)
        last_success = self._format_date(status.last_success_date) if status.last_success_date else "Never"
        
        # Calculate time since last success
        time_since_success = ""
        if status.last_success_date:
            delta = datetime.now() - status.last_success_date
            days = delta.days
            hours = delta.seconds // 3600
            if days > 0:
                time_since_success = f" ({days}d {hours}h ago)"
            else:
                time_since_success = f" ({hours}h ago)"
        
        # Create build URL
        build_link = f"<{status.build_url}|#{status.build_number}>" if status.build_url else f"#{status.build_number}"
        
        return {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"{status_emoji} *{status.config_name}*\n`{status.branch}`"
                },
                {
                    "type": "mrkdwn",
                    "text": f"Last build: {build_link}\n{last_build}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"✅ Last success:\n{last_success}{time_since_success}"
                }
            ]
        }
    
    def _get_status_emoji(self, status: str) -> str:
        """Get emoji for build status"""
        status_map = {
            'SUCCESS': '✅',
            'FAILURE': '❌',
            'ERROR': '❌',
            'UNKNOWN': '❓',
            'RUNNING': '🔄',
            'UNSTABLE': '⚠️'
        }
        return status_map.get(status.upper(), '❓')
    
    def _format_date(self, date: datetime) -> str:
        """Format date for display"""
        if not date:
            return "Unknown"
        return date.strftime('%Y-%m-%d %H:%M')
    
    def test_connection(self) -> bool:
        """Test Slack connection"""
        try:
            response = self.client.auth_test()
            self.logger.info(f"Connected to Slack as: {response['user']}")
            return True
        except SlackApiError as e:
            self.logger.error(f"Slack connection failed: {e}")
            return False
