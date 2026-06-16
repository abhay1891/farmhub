#!/bin/bash

echo "BUILD START"
pip install --break-system-packages -r requirements.txt
python manage.py collectstatic --no-input
echo "BUILD END"
