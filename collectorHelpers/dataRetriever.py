from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import config
import json
import logging
import os
import requests


logger = logging.getLogger(config.APP_NAME)

class DataRetriever:
  def __init__(self):
    self.url = config.DATA_ENDPOINT
    
  @staticmethod
  def validate_data(data: dict):
    return data.get("now") and data.get("messages") and isinstance(data.get("aircraft"), list)
  
  def retrieve_current_aircraft(self) -> dict:
    response = requests.get(self.url)
    
    if not response.ok:
      logger.error(f"Failed to retrieve aircraft data: {response.text}")
      return
    
    data: dict = response.json()
    if not DataRetriever.validate_data(data):
      logger.error(f"Response from aircraft.json does not contain valid data: {data}")
      return
    
    timestamp_utc = datetime.fromtimestamp(data.get("now"), tz=timezone.utc)
    timestamp_local = timestamp_utc.astimezone(ZoneInfo(config.TIMEZONE)) # convert to configured local time.
    timestamp_formatted = timestamp_local.strftime("%Y-%m-%dT%H:%M:%S-%Z") # Year-Month-DayTHour:Minute:Second-TimeZone
    timestamp_day_only = timestamp_local.strftime("%Y-%m-%d")
    
    filename = f"{timestamp_formatted}_data.json"
    dirname = f"{config.TARGET_DIR}/raw/{timestamp_day_only}"
    os.makedirs(dirname, exist_ok=True)
    
    try:
      with open(f"{dirname}/{filename}", 'w') as f:
        json.dump(data, f)
    except Exception:
      logger.error("Failed to save data to file.", exc_info=True)
      return
    
    logger.info(f"Successfully wrote file: {filename}")