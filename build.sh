#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

if [ "${SEED_ON_BUILD:-false}" = "true" ]; then
    python manage.py seed_shopluxe
fi
