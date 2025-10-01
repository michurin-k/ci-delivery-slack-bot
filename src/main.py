"""
Main entry point for TeamCity Slack Reporter
"""

import sys
import logging
from typing import List

from config_loader import ConfigLoader
from teamcity_client import TeamCityClient, BuildStatus
from slack_reporter import SlackReporter


def setup_logging():
    """Configure logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    return logging.getLogger(__name__)


def main():
    """Main execution function"""
    logger = setup_logging()
    logger.info("Starting TeamCity Slack Reporter")
    
    try:
        # Load configuration
        logger.info("Loading configuration...")
        config_loader = ConfigLoader()
        config = config_loader.load()
        logger.info(f"Loaded configuration for {len(config.builds)} builds")
        
        # Initialize clients
        logger.info("Initializing TeamCity client...")
        teamcity = TeamCityClient(config.teamcity_url, config.teamcity_token)
        if not teamcity.test_connection():
            logger.error("Failed to connect to TeamCity")
            sys.exit(1)
        
        logger.info("Initializing Slack client...")
        slack = SlackReporter(config.slack_bot_token)
        if not slack.test_connection():
            logger.error("Failed to connect to Slack")
            sys.exit(1)
        
        # Fetch build statuses
        logger.info("Fetching build statuses...")
        all_statuses: List[BuildStatus] = []
        
        for build_config in config.builds:
            logger.info(f"Fetching status for {build_config.name} ({build_config.id})")
            statuses = teamcity.get_build_status(
                config_id=build_config.id,
                config_name=build_config.name,
                group=build_config.group,
                branches=build_config.branches
            )
            all_statuses.extend(statuses)
            logger.info(f"Found {len(statuses)} build statuses for {build_config.name}")
        
        if not all_statuses:
            logger.warning("No build statuses found")
            sys.exit(0)
        
        logger.info(f"Total build statuses collected: {len(all_statuses)}")
        
        # Send report to Slack
        logger.info(f"Sending report to channels: {', '.join(config.slack_channels)}")
        success = slack.send_report(
            statuses=all_statuses,
            channels=config.slack_channels,
            report_title=config.report_title
        )
        
        if success:
            logger.info("Report sent successfully")
        else:
            logger.error("Some channels failed to receive the report")
            sys.exit(1)
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)
    
    logger.info("TeamCity Slack Reporter completed successfully")


if __name__ == "__main__":
    main()
