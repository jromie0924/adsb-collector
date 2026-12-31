import config
import json
import logging
import os
import pyarrow as pa
import pyarrow.parquet as pq
import re
import sys

from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


logger = logging.getLogger(config.APP_NAME)
file_pattern = r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-[A-Z]+_data\.json$' # yyyy-mm-ddTHH:MM:SS-TZ_data.json

class DataAggregator:
  def __init__(self):
    self.files = self.get_file_list()
  
  @staticmethod
  def convert_timestamp_to_local_string(ts: float) -> str:
    utc = datetime.fromtimestamp(ts, tz=timezone.utc)
    local = utc.astimezone(ZoneInfo(config.TIMEZONE))
    return local.strftime("%Y-%m-%dT%H:%M:%S")
    
  
  def get_file_list(self) -> list[str]:
    target_dir = f"{config.TARGET_DIR}/raw"
    regex = re.compile(file_pattern)
    
    matching_files = [
      f"{target_dir}/{file}" for file in os.listdir(target_dir)
      if regex.search(file) and os.path.isfile(os.path.join(target_dir, file))
    ]
    
    return matching_files
  
  def aggregate_files(self):
    error = False
    data_rows = []
    min_time = None
    max_time = 0
    for filename in self.files:
      try:
        with open(filename, 'r') as file:
          old_path = Path(file.name)
          data = json.load(file)
          data_rows.append(data)
          timestamp = data.get("now")
          if timestamp > max_time:
            max_time = timestamp
          if min_time is None or timestamp < min_time:
            min_time = timestamp
      except Exception:
        logger.error(f"Failed to load file: {filename}", exc_info=True)
        error = True
      
      # Rename file so it's not processed again
      suffix = "processed" if not error else "error"
      new_path = old_path.with_name(f"{old_path.name}.{suffix}")
      old_path.rename(new_path)
    
    start_ts = DataAggregator.convert_timestamp_to_local_string(min_time)
    end_ts = DataAggregator.convert_timestamp_to_local_string(max_time)
    filename = f"{config.TARGET_DIR}/aggregated/{start_ts}__{end_ts}_aggregated.parquet"
    directory = os.path.dirname(filename)
    os.makedirs(directory, exist_ok=True)
    table = pa.Table.from_pylist(data_rows)
    
    try:
      pq.write_table(table, filename, compression="zstd")
    except Exception:
      logger.error("Failed to write table to file.", exc_info=True)
      return