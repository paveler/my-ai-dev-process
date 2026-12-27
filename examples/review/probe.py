#!/usr/bin/env python3
"""Independent reference calculation for the queue example."""
import json
import sys

samples = json.load(sys.stdin)
print(json.dumps([free is not None and free - 1 >= 1 for free in samples]))
