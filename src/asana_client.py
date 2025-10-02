"""
Asana client for fetching project tasks and statistics
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import requests


class TaskStatus(Enum):
    """Asana task status types"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"
    CANCELLED = "cancelled"


@dataclass
class AsanaTask:
    """Asana task data model"""
    gid: str
    name: str
    assignee: Optional[str]
    status: str
    section: str  # Section/column name
    tech_project: Optional[str]  # Tech project from custom field
    due_on: Optional[datetime]
    created_at: datetime
    completed: bool
    permalink_url: str
    priority: Optional[str]
    custom_fields: Dict[str, Any]
    tags: List[str]
    
    @property
    def is_overdue(self) -> bool:
        """Check if task is overdue"""
        if not self.due_on or self.completed:
            return False
        return datetime.now(timezone.utc) > self.due_on.replace(tzinfo=timezone.utc)
    
    @property
    def days_until_due(self) -> Optional[int]:
        """Calculate days until due date"""
        if not self.due_on or self.completed:
            return None
        delta = self.due_on.replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)
        return delta.days
    
    @property
    def days_since_created(self) -> int:
        """Calculate days since task was created"""
        delta = datetime.now(timezone.utc) - self.created_at.replace(tzinfo=timezone.utc)
        return delta.days
    
    @property
    def is_stale(self) -> bool:
        """Check if task is stale (>1 day old, unassigned, initial status)"""
        return (self.days_since_created > 1 and 
                not self.assignee and 
                not self.completed and
                self.status in ['todo', 'new', 'backlog'])


@dataclass
class AsanaProjectStats:
    """Statistics for Asana project"""
    total_tasks: int
    open_tasks: int
    completed_tasks: int
    overdue_tasks: int
    unassigned_tasks: int
    stale_tasks: int  # Tasks >1 day old, unassigned, initial status
    tasks_by_status: Dict[str, int]
    tasks_by_section: Dict[str, int]
    tasks_by_tech_project: Dict[str, List[AsanaTask]]
    tasks_by_assignee: Dict[str, int]
    critical_tasks: List[AsanaTask]
    stale_tasks_list: List[AsanaTask]
    recent_completed: List[AsanaTask]


class AsanaClient:
    """Client for interacting with Asana API"""
    
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = "https://app.asana.com/api/1.0"
        self.headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json'
        }
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def get_project_tasks(self, project_gid: str, 
                         include_completed: bool = True,
                         modified_since: Optional[datetime] = None) -> List[AsanaTask]:
        """
        Fetch all tasks from an Asana project
        
        Args:
            project_gid: Asana project GID
            include_completed: Include completed tasks
            modified_since: Only get tasks modified after this date
            
        Returns:
            List of AsanaTask objects
        """
        tasks = []
        
        try:
            # Build query parameters
            params = {
                'project': project_gid,
                'opt_fields': 'gid,name,assignee.name,completed,completed_at,created_at,'
                             'due_on,due_at,notes,permalink_url,custom_fields,'
                             'tags.name,memberships.section.name'
            }
            
            if not include_completed:
                params['completed_since'] = 'now'
            
            if modified_since:
                params['modified_since'] = modified_since.isoformat()
            
            # Paginated request
            url = f"{self.base_url}/tasks"
            
            while url:
                response = self.session.get(url, params=params if url == f"{self.base_url}/tasks" else None)
                response.raise_for_status()
                
                data = response.json()
                
                for task_data in data.get('data', []):
                    task = self._parse_task(task_data)
                    if task:
                        tasks.append(task)
                
                # Check for next page
                url = data.get('next_page', {}).get('uri')
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching Asana tasks: {e}")
            
        return tasks
    
    def get_project_stats(self, project_gid: str, exclude_completed: bool = False) -> Optional[AsanaProjectStats]:
        """
        Get statistics for an Asana project
        
        Args:
            project_gid: Asana project GID
            exclude_completed: Whether to exclude completed tasks from stats
            
        Returns:
            AsanaProjectStats object with project statistics
        """
        tasks = self.get_project_tasks(project_gid, include_completed=not exclude_completed)
        
        if not tasks:
            return None
        
        # Filter completed if needed
        if exclude_completed:
            tasks = [t for t in tasks if not t.completed]
        
        # Calculate statistics
        total_tasks = len(tasks)
        completed_tasks = len([t for t in tasks if t.completed])
        open_tasks = total_tasks - completed_tasks
        overdue_tasks = len([t for t in tasks if t.is_overdue])
        unassigned_tasks = len([t for t in tasks if not t.assignee and not t.completed])
        
        # Find stale tasks (>1 day old, unassigned, initial status)
        stale_tasks_list = [t for t in tasks if t.is_stale]
        stale_tasks_count = len(stale_tasks_list)
        
        # Group by status
        tasks_by_status = {}
        for task in tasks:
            status = task.status
            tasks_by_status[status] = tasks_by_status.get(status, 0) + 1
        
        # Group by section
        tasks_by_section = {}
        for task in tasks:
            section = task.section
            tasks_by_section[section] = tasks_by_section.get(section, 0) + 1
        
        # Group by tech project
        tasks_by_tech_project = {}
        for task in tasks:
            if task.tech_project:
                if task.tech_project not in tasks_by_tech_project:
                    tasks_by_tech_project[task.tech_project] = []
                tasks_by_tech_project[task.tech_project].append(task)
        
        # Group by assignee
        tasks_by_assignee = {}
        for task in tasks:
            if task.assignee and not task.completed:
                tasks_by_assignee[task.assignee] = tasks_by_assignee.get(task.assignee, 0) + 1
        
        # Find critical tasks (overdue or due soon or stale)
        critical_tasks = []
        for task in tasks:
            if not task.completed:
                if task.is_overdue or task.is_stale:
                    critical_tasks.append(task)
                elif task.days_until_due is not None and task.days_until_due <= 2:
                    critical_tasks.append(task)
        
        # Sort critical tasks by priority and due date
        critical_tasks.sort(key=lambda t: (
            t.is_stale,  # Stale tasks first
            t.is_overdue,  # Then overdue
            t.due_on or datetime.max  # Then by due date
        ), reverse=True)
        
        # Get recently completed tasks (last 24 hours)
        recent_completed = []
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
        for task in tasks:
            if task.completed and task.created_at.replace(tzinfo=timezone.utc) > cutoff_time:
                recent_completed.append(task)
        
        return AsanaProjectStats(
            total_tasks=total_tasks,
            open_tasks=open_tasks,
            completed_tasks=completed_tasks,
            overdue_tasks=overdue_tasks,
            unassigned_tasks=unassigned_tasks,
            stale_tasks=stale_tasks_count,
            tasks_by_status=tasks_by_status,
            tasks_by_section=tasks_by_section,
            tasks_by_tech_project=tasks_by_tech_project,
            tasks_by_assignee=tasks_by_assignee,
            critical_tasks=critical_tasks[:10],  # Top 10 critical
            stale_tasks_list=stale_tasks_list[:10],  # Top 10 stale
            recent_completed=recent_completed
        )
    
    def _parse_task(self, task_data: Dict[str, Any]) -> Optional[AsanaTask]:
        """Parse raw task data from Asana API"""
        try:
            # Get assignee name
            assignee = None
            if task_data.get('assignee'):
                assignee = task_data['assignee'].get('name', 'Unknown')
            
            # Parse dates
            due_on = None
            if task_data.get('due_on'):
                due_on = datetime.fromisoformat(task_data['due_on'])
            elif task_data.get('due_at'):
                due_on = datetime.fromisoformat(task_data['due_at'].replace('Z', '+00:00'))
            
            created_at = datetime.fromisoformat(
                task_data['created_at'].replace('Z', '+00:00')
            )
            
            # Get section name
            section_name = 'Unknown'
            memberships = task_data.get('memberships', [])
            if memberships:
                section_name = memberships[0].get('section', {}).get('name', 'Unknown')
            
            # Determine status based on section name
            status = self._map_section_to_status(section_name)
            
            # Parse custom fields
            custom_fields = {}
            tech_project = None
            priority = 'Normal'
            
            for field in task_data.get('custom_fields', []):
                field_name = field.get('name', '')
                
                # Handle different field types
                if field.get('enum_value'):
                    field_value = field['enum_value'].get('name', '')
                elif field.get('text_value'):
                    field_value = field['text_value']
                elif field.get('number_value') is not None:
                    field_value = field['number_value']
                else:
                    field_value = field.get('display_value', '')
                
                if field_name and field_value:
                    custom_fields[field_name] = field_value
                    
                    # Extract Tech Project
                    if 'tech' in field_name.lower() and 'project' in field_name.lower():
                        tech_project = field_value
                    
                    # Extract Priority
                    if field_name.lower() == 'priority':
                        priority = field_value
            
            # Parse tags
            tags = [tag['name'] for tag in task_data.get('tags', [])]
            
            return AsanaTask(
                gid=task_data['gid'],
                name=task_data['name'],
                assignee=assignee,
                status=status,
                section=section_name,
                tech_project=tech_project,
                due_on=due_on,
                created_at=created_at,
                completed=task_data.get('completed', False),
                permalink_url=task_data.get('permalink_url', ''),
                priority=priority,
                custom_fields=custom_fields,
                tags=tags
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to parse task: {e}")
            return None
    
    def _map_section_to_status(self, section_name: str) -> str:
        """Map section name to status category"""
        section_lower = section_name.lower()
        
        if any(word in section_lower for word in ['done', 'complete', 'finished']):
            return 'done'
        elif any(word in section_lower for word in ['progress', 'doing', 'working']):
            return 'in_progress'
        elif any(word in section_lower for word in ['blocked', 'hold', 'waiting']):
            return 'blocked'
        elif any(word in section_lower for word in ['review', 'testing', 'qa']):
            return 'review'
        else:
            return 'todo'
    
    def test_connection(self) -> bool:
        """Test Asana API connection"""
        try:
            response = self.session.get(f"{self.base_url}/users/me")
            response.raise_for_status()
            user_data = response.json()
            self.logger.info(f"Connected to Asana as: {user_data['data']['name']}")
            return True
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Asana connection failed: {e}")
            return False


class AsanaReportFormatter:
    """Format Asana data for Slack reports"""
    
    @staticmethod
    def create_stats_blocks(stats: AsanaProjectStats, project_name: str, 
                           section_to_build_mapping: Dict[str, str] = None) -> List[Dict[str, Any]]:
        """Create Slack blocks for Asana statistics"""
        blocks = []
        
        # Header
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*🔧 {project_name} - Issues Status*"
            }
        })
        
        # Summary statistics with stale tasks highlight
        summary_text = (
            f"*Total:* {stats.total_tasks} | "
            f"*Open:* {stats.open_tasks} | "
            f"*Overdue:* 🔴 {stats.overdue_tasks} | "
            f"*Unassigned:* ⚠️ {stats.unassigned_tasks}"
        )
        
        if stats.stale_tasks > 0:
            summary_text += f" | *Stale (>1d, unassigned):* 🚨 {stats.stale_tasks}"
        
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": summary_text
            }
        })
        
        # Tasks by Tech Project
        if stats.tasks_by_tech_project:
            project_text = "*📊 Tasks by Project:*\n"
            for tech_project, tasks in sorted(stats.tasks_by_tech_project.items()):
                open_count = len([t for t in tasks if not t.completed])
                total_count = len(tasks)
                unassigned = len([t for t in tasks if not t.assignee and not t.completed])
                
                status_emoji = "✅" if open_count == 0 else "⚠️" if unassigned > 0 else "📌"
                project_text += f"{status_emoji} *{tech_project}:* {open_count}/{total_count} open"
                if unassigned > 0:
                    project_text += f" ({unassigned} unassigned)"
                project_text += "\n"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": project_text
                }
            })
        
        # Stale tasks (>1 day old, unassigned, initial status)
        if stats.stale_tasks_list:
            stale_text = "*🚨Need attention:*\n"
            for task in stats.stale_tasks_list[:5]:
                days_old = task.days_since_created
                section_info = f" [{task.section}]" if task.section else ""
                tech_proj = f" ({task.tech_project})" if task.tech_project else ""
                
                stale_text += f"• <{task.permalink_url}|{task.name[:40]}...>{tech_proj}{section_info} - *{days_old} days old*\n"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": stale_text
                }
            })
        
        # # Critical tasks (overdue or due soon)
        # critical_non_stale = [t for t in stats.critical_tasks if not t.is_stale]
        # if critical_non_stale:
        #     critical_text = "*⏰ Time-sensitive Tasks:*\n"
        #     for task in critical_non_stale[:5]:
        #         status_icon = "🔴" if task.is_overdue else "⚠️"
        #         due_text = f"Due: {task.due_on.strftime('%b %d')}" if task.due_on else "No due date"
        #         assignee_text = task.assignee or "Unassigned"
        #         tech_proj = f" ({task.tech_project})" if task.tech_project else ""
        #
        #         critical_text += f"{status_icon} <{task.permalink_url}|{task.name[:40]}...>{tech_proj} ({assignee_text}) - {due_text}\n"
        #
        #     blocks.append({
        #         "type": "section",
        #         "text": {
        #             "type": "mrkdwn",
        #             "text": critical_text
        #         }
        #     })
        
        # # Tasks by section (if mapping provided)
        # if section_to_build_mapping and stats.tasks_by_section:
        #     section_text = "*🗂️ Tasks by Section/Build:*\n"
        #     for section, count in sorted(stats.tasks_by_section.items()):
        #         build_name = section_to_build_mapping.get(section, section)
        #         section_text += f"• {build_name}: {count} tasks\n"
        #
        #     blocks.append({
        #         "type": "section",
        #         "text": {
        #             "type": "mrkdwn",
        #             "text": section_text
        #         }
        #     })
        
        # # Tasks by assignee (top performers)
        # if stats.tasks_by_assignee:
        #     assignee_text = "*👥 Active Assignees:*\n"
        #     sorted_assignees = sorted(stats.tasks_by_assignee.items(),
        #                              key=lambda x: x[1], reverse=True)[:5]
        #     for assignee, count in sorted_assignees:
        #         assignee_text += f"• {assignee}: {count} tasks\n"
        #
        #     blocks.append({
        #         "type": "section",
        #         "text": {
        #             "type": "mrkdwn",
        #             "text": assignee_text
        #         }
        #     })
        
        return blocks
    
    @staticmethod
    def create_detailed_task_list(tasks: List[AsanaTask], title: str) -> List[Dict[str, Any]]:
        """Create detailed task list for Slack"""
        blocks = []
        
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{title}*"
            }
        })
        
        for task in tasks[:10]:  # Limit to 10 tasks
            status_emoji = "✅" if task.completed else "🔄" if task.status == "in_progress" else "📌"
            assignee_text = task.assignee or "Unassigned"
            tech_proj = f"[{task.tech_project}]" if task.tech_project else ""
            
            task_text = (
                f"{status_emoji} <{task.permalink_url}|{task.name}>\n"
                f"   {tech_proj} Section: {task.section} | Assignee: {assignee_text} | Status: {task.status}"
            )
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": task_text
                }
            })
        
        return blocks
