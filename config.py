import os

class Config:
    """إعدادات التطبيق الأساسية"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///laundry.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # إعدادات التطبيق
    APP_NAME = 'غسل وصل - منصة خدمات المغاسل'
    ITEMS_PER_PAGE = 12
    
    # إعدادات الموقع الافتراضية (سكاكا)
    DEFAULT_LATITUDE = 29.9533
    DEFAULT_LONGITUDE = 40.2064
    SEARCH_RADIUS_KM = 10
