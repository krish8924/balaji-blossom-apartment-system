"""Run from any directory: python scripts/seed_mongodb.py --demo"""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings")
from django.core.management import execute_from_command_line
execute_from_command_line(["manage.py","seed_mongodb",*sys.argv[1:]])
