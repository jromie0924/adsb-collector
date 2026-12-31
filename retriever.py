import config
import logging
import setup
import sys

from collectorHelpers.dataRetriever import DataRetriever


if __name__ == "__main__":
  log_file = f"{config.TARGET_DIR}/logs/retriever/adsb-retriever.log"
  setup.init_logger(log_file=log_file, backupCount=5)
  logger = logging.getLogger(config.APP_NAME)
  
  logger.info("Performing a system check...")
  if not setup.sys_check():
    logger.error(f"Tracker-log drive is not mounted at {config.MOUNT_POINT}. Exiting.")
    sys.exit(1)
  logger.info("System check completed successfully.")

  retriever = DataRetriever()
  retriever.retrieve_current_aircraft()