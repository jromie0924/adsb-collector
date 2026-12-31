from logging.handlers import TimedRotatingFileHandler

import config
import logging
import os
import sys


def init_logger(log_file: str, backupCount=30):
  logger = logging.getLogger(config.APP_NAME)
  logger.setLevel(config.LOGGER_LEVEL)
  
  dir = os.path.dirname(log_file)
  os.makedirs(dir, exist_ok=True)
  
  formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
  
  stream_handler = logging.StreamHandler(sys.stdout)
  stream_handler.setFormatter(formatter)
  
  file_handler = TimedRotatingFileHandler(log_file, when='midnight', interval=1, backupCount=backupCount)
  file_handler.setFormatter(formatter)
  
  logger.addHandler(file_handler)
  logger.addHandler(stream_handler)
  
def sys_check() -> bool:
  return os.path.ismount(config.MOUNT_POINT)