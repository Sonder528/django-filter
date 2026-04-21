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
            'django.contrib.auth',
            'django_filters',
            'tests',
        ],
        USE_TZ=True,
    )

django.setup()

from django.core.management import call_command
from django.test.utils import setup_test_environment

setup_test_environment()

call_command('migrate', '--run-syncdb', verbosity=0)

from django_filters import filters
from django_filters.filterset import FilterSet
from tests.models import User, Book

print("=" * 60)
print("演示 1: 基本用法 - 创建测试数据")
print("=" * 60)

user1 = User.objects.create(username='alice', first_name='Alice', last_name='Smith', status=0, is_active=True)
user2 = User.objects.create(username='bob', first_name='Bob', last_name='Jones', status=1, is_active=True)
user3 = User.objects.create(username='charlie', first_name='Charlie', last_name='Brown', status=2, is_active=False)

book1 = Book.objects.create(title='Django for Beginners', price=29.99, average_rating=4.5)
book2 = Book.objects.create(title='Python Cookbook', price=39.99, average_rating=4.8)
book3 = Book.objects.create(title='Learning Django', price=34.99, average_rating=4.2)

print(f"创建了 {User.objects.count()} 个用户")
print(f"创建了 {Book.objects.count()} 本书")

print("\n" + "=" * 60)
print("演示 2: 基本 FilterSet + summary")
print("=" * 60)

class UserFilter(FilterSet):
    class Meta:
        model = User
        fields = ['username', 'status', 'is_active']

print("\n--- 无数据的 FilterSet (未绑定) ---")
f = UserFilter()
print("is_bound:", f.is_bound)
print("\nSummary:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n--- 绑定数据且有效的情况 ---")
f = UserFilter({'username': 'alice', 'status': '0'})
print("is_bound:", f.is_bound)
print("is_valid:", f.is_valid())
print("\nSummary:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n--- 绑定数据但有错误的情况 ---")
f = UserFilter({'status': 'invalid_number'})
print("is_bound:", f.is_bound)
print("is_valid:", f.is_valid())
print("\nSummary:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n" + "=" * 60)
print("演示 3: 使用 CharFilter 的 method 参数 + summary")
print("=" * 60)

class AdvancedUserFilter(FilterSet):
    search = filters.CharFilter(method='search_filter', label='Search')
    
    class Meta:
        model = User
        fields = ['search', 'status', 'is_active']
    
    def search_filter(self, queryset, name, value):
        return queryset.filter(username__icontains=value)

f = AdvancedUserFilter({'search': 'li'})
print("Searching for 'li' in username...")
print("\nSummary:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n" + "=" * 60)
print("演示 4: 使用数值范围过滤 + summary")
print("=" * 60)

class BookFilter(FilterSet):
    class Meta:
        model = Book
        fields = {
            'price': ['exact', 'gte', 'lte'],
            'average_rating': ['exact', 'gte', 'lte'],
        }

f = BookFilter({'price__gte': '30', 'average_rating__gte': '4.3'})
print("过滤价格 >= 30 且评分 >= 4.3 的书籍...")
print("is_valid:", f.is_valid())
print("\nSummary:")
print(json.dumps(dict(f.summary), indent=2, default=str))

print("\n" + "=" * 60)
print("演示 5: summary 可序列化 (JSON dump)")
print("=" * 60)

f = UserFilter({'username': 'alice'})
summary_data = dict(f.summary)
json_output = json.dumps(summary_data, indent=2, default=str)
print("JSON 格式的 summary:")
print(json_output)

print("\n" + "=" * 60)
print("演示 6: 检查 available_filters 中的元数据")
print("=" * 60)

f = AdvancedUserFilter()
print("Available filters:")
for name, info in f.summary['available_filters'].items():
    print(f"  - {name}:")
    print(f"      field_name: {info['field_name']}")
    print(f"      lookup_expr: {info['lookup_expr']}")
    print(f"      label: {info['label']}")
    print(f"      method: {info['method']}")

print("\n" + "=" * 60)
print("演示完成！")
print("=" * 60)
