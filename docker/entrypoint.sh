#!/bin/sh
python scripts/create_superadmin.py
exec gunicorn --bind 0.0.0.0:5000 --workers 2 wsgi:app
