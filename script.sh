#!/bin/bash
cd "$(dirname "$0")";
CWD="$(pwd)"
echo $CWD

PYTHON_BIN="python3.10"

$PYTHON_BIN -m venv env

source env/bin/activate

# python3 -m pip install -r requirements.txt


echo "[INFO] Installing Python dependencies from offline .whl files..."
pip install --no-index --find-links=wh_file wh_file/* || true
echo "[INFO] Dependencies installed successfully."


# Capture the output of the docker inspect command
# port=$(docker inspect usecase_mongo --format '{{ (index .Endpoint.Ports 0).PublishedPort }}')

# python3 khanij.py $port
python3 khanij.py 27017