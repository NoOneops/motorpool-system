# Motorpool System

A Django-based motorpool management application for handling vehicle requests, maintenance tracking, driver logs, and inventory records.

Hi, this is BEN, and I’m working on this project right now. There are still many things to fix, but the core workflow is in place.

## Requirements

- Python 3.11+
- Django 6.0.x
- Pillow

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Apply migrations:
   `python manage.py migrate`
4. Create a superuser:
   `python manage.py createsuperuser`
5. Run the development server:
   `python manage.py runserver 0.0.0.0:8000`

## Default access

- Homepage: http://127.0.0.1:8000/
- Admin panel: http://127.0.0.1:8000/admin/
- Staff login page: http://127.0.0.1:8000/login/

## Notes

- Set `DJANGO_SECRET_KEY` in production.
- For local development, the project defaults to `DEBUG=True` unless `DJANGO_DEBUG=False` is provided.
