#!/bin/bash
cd "$(dirname "$0")/.."; source .venv/bin/activate
while pgrep -f "code/fetch_olb.py" > /dev/null; do sleep 20; done
python code/fetch_olb.py
echo OLBDONE
