#!/usr/bin/env python
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.staticfiles',
            'django.contrib.auth',
            'rest_framework',
            'django_filters',
            'tests.rest_framework',
            'tests',
        ],
        USE_TZ=True,
        ROOT_URLCONF='tests.urls',
        SECRET_KEY='foobar',
        TEMPLATES=[
            {
                'BACKEND': 'django.template.backends.django.DjangoTemplates',
                'APP_DIRS': True,
            }
        ],
        STATIC_URL='/static/',
        DEFAULT_AUTO_FIELD='django.db.models.BigAutoField',
    )

django.setup()

from django.core.management import call_command
from django.test.utils import setup_test_environment

setup_test_environment()

call_command('migrate', '--run-syncdb', verbosity=0)

from django_filters.rest_framework import FilterSet, filters
from tests.models import User, Book
from tests.rest_framework.models import BasicModel, FilterableItem

print("=" * 60)
print("REST Framework 集成演示")
print("=" * 60)

User.objects.create(username='alice', first_name='Alice', last_name='Smith', status=0, is_active=True)
User.objects.create(username='bob', first_name='Bob', last_name='Jones', status=1, is_active=True)
User.objects.create(username='charlie', first_name='Charlie', last_name='Brown', status=2, is_active=False)

print("\n--- 1. 使用 django_filters.rest_framework.FilterSet ---")

class UserFilter(FilterSet):
    search = filters.CharFilter(method='search_filter')
    
    class Meta:
        model = User
        fields = ['username', 'status', 'is_active', 'search']
    
    def search_filter(self, queryset, name, value):
        return queryset.filter(username__icontains=value)

f = UserFilter({'username': 'alice', 'status': '0'})
print("is_bound:", f.is_bound)
print("is_valid:", f.is_valid())
print("\nsummary 属性存在:", hasattr(f, 'summary'))

print("\nsummary 内容:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n--- 2. 验证继承关系 ---")
from django_filters.filterset import FilterSet as BaseFilterSet
print("rest_framework.FilterSet 继承自 BaseFilterSet:", issubclass(FilterSet, BaseFilterSet))

print("\n--- 3. 测试无效输入 ---")
f = UserFilter({'status': 'invalid'})
print("is_valid:", f.is_valid())
print("\nsummary['errors']:")
print(json.dumps(f.summary['errors'], indent=2, default=str))

print("\n--- 4. 测试 range 查找 ---")

Book.objects.create(title='Book1', price=10.00, average_rating=4.0)
Book.objects.create(title='Book2', price=20.00, average_rating=4.5)
Book.objects.create(title='Book3', price=30.00, average_rating=5.0)

class BookFilter(FilterSet):
    class Meta:
        model = Book
        fields = {
            'price': ['exact', 'gte', 'lte'],
        }

f = BookFilter({'price__gte': '15', 'price__lte': '25'})
print("is_valid:", f.is_valid())
print("count:", f.summary['count'])
print("\nactive_filters:")
print(json.dumps(dict(f.summary['active_filters']), indent=2, default=str))

print("\n" + "=" * 60)
print("REST Framework 集成验证完成！")
print("=" * 60)
