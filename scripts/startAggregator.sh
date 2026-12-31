#!/bin/bash

set -e

SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
cd "$SCRIPT_DIR/.." || exit 1

exec /home/jackson/.local/share/virtualenvs/adsb-collector-3AswEVZj/bin/python aggregator.py