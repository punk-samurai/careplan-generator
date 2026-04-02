from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-mvp-key-change-in-production'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'django.contrib.auth',
    'corsheaders',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'backend.urls'

# 允许前端（React）跨域访问
CORS_ALLOW_ALL_ORIGINS = True

# 数据库：Day 2 不用，先注释掉
DATABASES = {}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
