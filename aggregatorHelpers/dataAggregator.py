import config
import json
import logging
import os
import pyarrow as pa
import pyarrow.parquet as pq
import re
import shutil
import tarfile
import zstandard as zstd

from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


'''
TODO:
Filter out aircraft with alt_baro set to "ground" to prevent from breaking the parquet schema.
'''

logger = logging.getLogger(config.APP_NAME)
file_pattern = r'^\d{4}\d{2}\d{2}T\d{2}\d{2}\d{2}_data\.json$' # yyyymmddTHHMMSS_data.json

class DataAggregator:
  def __init__(self):
    self.files = self.get_file_list()
  
  @staticmethod
  def convert_timestamp_to_local_string(ts: float) -> str:
    utc = datetime.fromtimestamp(ts, tz=timezone.utc)
    local = utc.astimezone(ZoneInfo(config.TIMEZONE))
    return local.strftime("%Y%m%dT%H%M%S")
  
  @staticmethod
  def compress_directory(dir_path: Path):
    cctx = zstd.ZstdCompressor(level=3, threads=-1)
    with open(f"{dir_path.resolve()}.tar.zst", "wb") as file:
      with cctx.stream_writer(file) as zst_stream:
        with tarfile.open(fileobj=zst_stream, mode="w:") as tar:
          tar.add(dir_path, arcname=f"{dir_path.name}")
    
    shutil.rmtree(dir_path.resolve())
  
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
    temp_dir = Path(f"{config.TARGET_DIR}/raw/.temp")
    os.makedirs(str(temp_dir.resolve()), exist_ok=True)
    for filename in self.files:
      error = False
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
      
      # Move or rename file so it's not processed again.
      if not error:
        shutil.move(filename, temp_dir)
      else:
        new_path = old_path.with_name(f"{old_path.name}.error")
        old_path.rename(new_path)
        error = False
      
    if len(self.files):
      start_ts = DataAggregator.convert_timestamp_to_local_string(min_time)
      end_ts = DataAggregator.convert_timestamp_to_local_string(max_time)
      
      new_dir = Path(f"{str(temp_dir.resolve().parent)}/{start_ts}__{end_ts}")
      temp_dir.rename(new_dir)
      
      self.compress_directory(new_dir)
      
      filename = f"{config.TARGET_DIR}/aggregated/{start_ts}__{end_ts}_aggregated.parquet"
      directory = os.path.dirname(filename)
      os.makedirs(directory, exist_ok=True)
      table = pa.Table.from_pylist(data_rows)
      
      try:
        pq.write_table(table, filename, compression="zstd")
      except Exception:
        logger.error("Failed to write table to file.", exc_info=True)
        return