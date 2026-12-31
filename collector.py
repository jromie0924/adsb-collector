import config
import logging
import os
import sys

from logging.handlers import TimedRotatingFileHandler

from collectorHelpers.dataRetriever import DataRetriever


LOG_FILE = f"{config.TARGET_DIR}/logs/collector/adsb-collector.log"

def init_logger():
  logger = logging.getLogger(config.APP_NAME)
  logger.setLevel(config.LOGGER_LEVEL)
  
  dir = os.path.dirname(LOG_FILE)
  os.makedirs(dir, exist_ok=True)
  
  formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
  
  stream_handler = logging.StreamHandler(sys.stdout)
  stream_handler.setFormatter(formatter)
  
  file_handler = TimedRotatingFileHandler(LOG_FILE, when='midnight', interval=1, backupCount=30)
  file_handler.setFormatter(formatter)
  
  logger.addHandler(file_handler)
  logger.addHandler(stream_handler)
  

def sys_check() -> bool:
  return os.path.ismount(config.MOUNT_POINT)


if __name__ == "__main__":
  init_logger()
  logger = logging.getLogger(config.APP_NAME)
  
  logger.info("Performing a system check...")
  if not sys_check():
    logger.error(f"ERROR - tracker-log drive is not mounted at {config.MOUNT_POINT}. Exiting.")
    sys.exit(1)
  logger.info("System check completed successfully.")

  retriever = DataRetriever()
  retriever.retrieve_current_aircraft()