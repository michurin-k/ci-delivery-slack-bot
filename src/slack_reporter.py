"""
Slack reporter for sending formatted build status reports
"""

import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from teamcity_client import BuildStatus
from asana_client import AsanaProjectStats, AsanaReportFormatter


class SlackReporter:
    """Format and send build status reports to Slack"""
    
    def __init__(self, bot_token: str):
        self.client = WebClient(token=bot_token)
        self.logger = logging.getLogger(__name__)
    
    def send_report(self, statuses: List[BuildStatus], channels: List[str], 
                   report_title: str, asana_stats: Optional[AsanaProjectStats] = None,
                   asana_project_name: str = None, section_mapping: Dict[str, str] = None) -> bool:
        """Send formatted report to Slack channels with optional Asana statistics"""
        blocks = self._create_report_blocks(statuses, report_title, asana_stats, asana_project_name, section_mapping)
        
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
                              report_title: str, asana_stats: Optional[AsanaProjectStats] = None,
                              asana_project_name: str = None, section_mapping: Dict[str, str] = None) -> List[Dict[str, Any]]:
        """Create Slack Block Kit blocks for the report"""
        blocks = []
        
        # Compact header with timestamp
        current_time = datetime.now(timezone.utc)
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*📊 {report_title}*\n_Generated: {current_time.strftime('%Y-%m-%d %H:%M UTC')}_"
            }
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
            
            # Group header with summary
            summary = self._get_group_summary(group_statuses)
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{group_name}* {summary}"
                }
            })
            
            # Build statuses - using full width sections instead of fields
            for status in group_statuses:
                blocks.extend(self._create_build_blocks_compact(status))
        
        # Add Asana stats if provided
        if asana_stats and asana_project_name:
            asana_blocks = AsanaReportFormatter.create_stats_blocks(
                asana_stats, asana_project_name, section_mapping
            )
            blocks.extend(asana_blocks)
        
        # Footer
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "_Automated TeamCity Reporter_"
                }
            ]
        })
        
        return blocks
    
    def _get_group_summary(self, statuses: List[BuildStatus]) -> str:
        """Get a summary of statuses for a group"""
        success_count = sum(1 for s in statuses if s.status == 'SUCCESS')
        failed_count = sum(1 for s in statuses if s.status in ['FAILURE', 'ERROR'])
        no_builds_count = sum(1 for s in statuses if s.status == 'NO_BUILDS')
        total_count = len(statuses)
        
        # Adjust the display based on what we have
        if no_builds_count > 0:
            active_count = total_count - no_builds_count
            if success_count == active_count and active_count > 0:
                return f"✅ _{success_count}/{total_count}_"
            elif failed_count > 0:
                return f"❌ _{success_count}/{total_count}_"
            else:
                return f"⚠️ _{success_count}/{total_count}_"
        elif success_count == total_count:
            return f"✅ _{total_count}/{total_count}_"
        elif success_count == 0:
            return f"❌ _0/{total_count}_"
        else:
            return f"⚠️ _{success_count}/{total_count}_"
    
    def _create_build_blocks_compact(self, status: BuildStatus) -> List[Dict[str, Any]]:
        """Create compact blocks for a single build status using full width"""
        blocks = []
        
        # Status emoji for build name
        name_emoji = self._get_status_emoji(status.status)
        
        # Handle NO_BUILDS status specially
        if status.status == 'NO_BUILDS':
            no_builds_text = f"⚪ *{status.config_name}* `{status.branch}` - _No builds found_"
            if status.has_recent_builds_other_branch and status.latest_other_branch:
                no_builds_text += f" _(recent build on {status.latest_other_branch})_"
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": no_builds_text
                }
            })
            return blocks
        
        # Format build time and check if recent (< 24 hours)
        last_build_str = 'Never'
        build_is_recent = False
        build_time_ago = ''
        
        if status.last_build_date:
            # Use shorter date format
            last_build_str = status.last_build_date.strftime('%d %b')
            # Calculate time difference
            time_diff = datetime.now(timezone.utc) - status.last_build_date.replace(tzinfo=timezone.utc)
            hours_ago = int(time_diff.total_seconds() / 3600)
            
            if hours_ago < 1:
                minutes_ago = int(time_diff.total_seconds() / 60)
                build_time_ago = f"{minutes_ago}m"
            elif hours_ago < 24:
                build_time_ago = f"{hours_ago}h"
                build_is_recent = True
            else:
                days_ago = int(hours_ago / 24)
                if days_ago > 7:
                    build_time_ago = f"⚠️{days_ago}d"  # Warning for old builds
                else:
                    build_time_ago = f"{days_ago}d"
        
        # Format success time
        last_success_str = 'Never'
        success_time_ago = ''
        builds_match = False
        
        if status.last_success_date:
            last_success_str = status.last_success_date.strftime('%d %b')
            time_diff = datetime.now(timezone.utc) - status.last_success_date.replace(tzinfo=timezone.utc)
            hours_ago = int(time_diff.total_seconds() / 3600)

            if hours_ago < 1:
                minutes_ago = int(time_diff.total_seconds() / 60)
                success_time_ago = f"{minutes_ago}m ago"
            elif hours_ago < 24:
                success_time_ago = f"{hours_ago}h ago"
            else:
                days_ago = int(hours_ago / 24)
                if days_ago > 7:
                    success_time_ago = f"⚠️{days_ago}d ago"  # Warning for old success
                else:
                    success_time_ago = f"{days_ago}d ago"
            # Check if last build equals last success
            # if status.last_build_date and status.last_success_date:
            #     time_diff_builds = abs((status.last_build_date - status.last_success_date).total_seconds())
            #     builds_match = time_diff_builds < 60  # Within 1 minute means same build
            
            # if not builds_match:
            #     # Calculate time difference for success
            #     time_diff = datetime.now(timezone.utc) - status.last_success_date.replace(tzinfo=timezone.utc)
            #     hours_ago = int(time_diff.total_seconds() / 3600)
                

        
        # Build number
        build_num = f"#{status.build_number}" if status.build_number else "#N/A"
        
        # Create link to TeamCity
        teamcity_link = f"<{status.build_url}|→TC>" if status.build_url else ""
        
        # Format build status indicator
        if status.status == 'SUCCESS' and build_is_recent:
            build_indicator = ""
            build_style = ""  # Use backticks for green highlight
        elif status.status == 'SUCCESS':
            build_indicator = ""
            build_style = ""
        else:
            build_indicator = ""
            build_style = ""
        
        # Format success indicator
        # success_style = "`" if builds_match else ""
        success_style = ""
        # Create single-line compact format

        build_line = f"{build_indicator}*Last Build:* {build_style}{build_num} | {last_build_str} | {build_style}_{build_time_ago} ago_  "
        success_line = f"*Last Success:* {success_style}{last_success_str} | {success_style}_{success_time_ago}_"
        
        # Main section with build info on single line
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"{name_emoji} *{status.config_name}* {build_line}{success_line} {teamcity_link}"
            }
        })
        
        return blocks
    
    # def _create_build_block(self, status: BuildStatus) -> Dict[str, Any]:
    #     """Create a block for a single build status with three-column layout (alternative)"""
    #     # Status emoji for build name
    #     name_emoji = self._get_status_emoji(status.status)
    #
    #     # Format build time - SHORTER format
    #     last_build_str = 'Never'
    #     build_is_recent = False
    #     build_time_ago = ''
    #
    #     if status.last_build_date:
    #         # Shorter date: MM-DD HH:MM
    #         last_build_str = status.last_build_date.strftime('%m-%d %H:%M')
    #         time_diff = datetime.now(timezone.utc) - status.last_build_date.replace(tzinfo=timezone.utc)
    #         hours_ago = int(time_diff.total_seconds() / 3600)
    #
    #         if hours_ago < 1:
    #             minutes_ago = int(time_diff.total_seconds() / 60)
    #             build_time_ago = f"({minutes_ago}m)"
    #         elif hours_ago < 24:
    #             build_time_ago = f"({hours_ago}h)"
    #             build_is_recent = True
    #         else:
    #             days_ago = int(hours_ago / 24)
    #             build_time_ago = f"(⚠️{days_ago}d)"
    #
    #     # Format success time - SHORTER format
    #     last_success_str = 'Never'
    #     success_time_ago = ''
    #     builds_match = False
    #
    #     if status.last_success_date:
    #         last_success_str = status.last_success_date.strftime('%m-%d %H:%M')
    #         time_diff = datetime.now(timezone.utc) - status.last_success_date.replace(tzinfo=timezone.utc)
    #         hours_ago = int(time_diff.total_seconds() / 3600)
    #         if hours_ago < 1:
    #             minutes_ago = int(time_diff.total_seconds() / 60)
    #             success_time_ago = f"({minutes_ago}m)"
    #         elif hours_ago < 24:
    #             success_time_ago = f"({hours_ago}h)"
    #         else:
    #             days_ago = int(hours_ago / 24)
    #             success_time_ago = f"(⚠️{days_ago}d)"
    #         # if status.last_build_date and status.last_success_date:
    #
    #         #
    #         # if not builds_match:
    #
    #
    #
    #
    #     # Shorter build number
    #     build_num = f"#{status.build_number}" if status.build_number else ""
    #
    #     # Format build text - COMPACT
    #     if status.status == 'SUCCESS' and build_is_recent:
    #         last_build_text = f"✅`{build_num} {last_build_str}`{build_time_ago}"
    #     elif status.status == 'SUCCESS':
    #         last_build_text = f"✅{build_num} {last_build_str} {build_time_ago}"
    #     else:
    #         last_build_text = f"{build_num} {last_build_str} {build_time_ago}"
    #
    #     # Format success text - COMPACT
    #     if builds_match:
    #         last_success_text = f"`{last_success_str}` "
    #     elif last_success_str == 'Never':
    #         last_success_text = last_success_str
    #     else:
    #         last_success_text = f"{last_success_str}{success_time_ago}"
    #
    #     # Shorter link
    #     teamcity_link = f"<{status.build_url}|→TC>" if status.build_url else "TC"
    #
    #     # Create compact three-column layout
    #     fields = [
    #         {
    #             "type": "mrkdwn",
    #             "text": f"{name_emoji} *{status.config_name}*\n`{status.branch}`"
    #         },
    #         {
    #             "type": "mrkdwn",
    #             "text": f"B: {last_build_text}\nS: {last_success_text}"
    #         },
    #         {
    #             "type": "mrkdwn",
    #             "text": teamcity_link
    #         }
    #     ]
    #
    #     return {
    #         "type": "section",
    #         "fields": fields
    #     }
    #
    def _get_status_emoji(self, status: str) -> str:
        """Get emoji for build status"""
        status_map = {
            'SUCCESS': '✅',
            'FAILURE': '❌',
            'ERROR': '🔴',
            'UNKNOWN': '❓',
            'NO_BUILDS': '⚪',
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
