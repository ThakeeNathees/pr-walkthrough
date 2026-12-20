#!/usr/bin/env python3
"""Print the work folder for the current checkout (tour.json, diff.json and the built page live there).

  workdir.py            print the folder
  workdir.py --clean    delete it (the shared audio cache is kept)
"""
import shutil
import sys

from common import work_dir

d = work_dir()
if "--clean" in sys.argv[1:]:
    shutil.rmtree(d)
    print(f"removed {d}")
else:
    print(d)
