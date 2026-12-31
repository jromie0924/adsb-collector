from aggregatorHelpers.dataAggregator import DataAggregator
import config
import logging
import setup
import sys

if __name__ == "__main__":
  log_file = f"{config.TARGET_DIR}/logs/aggregator/adsb-aggregator.log"
  setup.init_logger(log_file=log_file)
  logger = logging.getLogger(config.APP_NAME)
  
  if not setup.sys_check():
    logger.error(f"Tracker-log drive is not mounted at {config.MOUNT_POINT}. Exiting.")
    sys.exit(1)
  
  aggregator = DataAggregator()
  aggregator.aggregate_files()