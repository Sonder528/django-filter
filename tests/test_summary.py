import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

from django.test import TestCase

from django_filters import filters
from django_filters.filterset import FilterSet, BaseFilterSet

from .models import User, Book, Article


class FilterSetSummaryTests(TestCase):
    
    @classmethod
    def setUpTestData(cls):
        cls.user1 = User.objects.create(
            username='alice',
            first_name='Alice',
            last_name='Smith',
            status=0,
            is_active=True
        )
        cls.user2 = User.objects.create(
            username='bob',
            first_name='Bob',
            last_name='Jones',
            status=1,
            is_active=True
        )
        cls.user3 = User.objects.create(
            username='charlie',
            first_name='Charlie',
            last_name='Brown',
            status=2,
            is_active=False
        )
    
    def test_summary_is_property(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username']
        
        f = TestFilter()
        self.assertTrue(hasattr(f, 'summary'))
    
    def test_summary_unbound(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username', 'status']
        
        f = TestFilter()
        summary = f.summary
        
        self.assertFalse(summary['is_bound'])
        self.assertIsNone(summary['is_valid'])
        self.assertIsNone(summary['count'])
        self.assertEqual(summary['errors'], {})
        self.assertEqual(summary['cleaned_values'], {})
        self.assertEqual(summary['active_filters'], {})
        
        self.assertIn('username', summary['available_filters'])
        self.assertIn('status', summary['available_filters'])
    
    def test_summary_bound_valid(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username']
        
        f = TestFilter({'username': 'alice'})
        summary = f.summary
        
        self.assertTrue(summary['is_bound'])
        self.assertTrue(summary['is_valid'])
        self.assertEqual(summary['count'], 1)
        self.assertEqual(summary['raw_input'], {'username': 'alice'})
        self.assertEqual(summary['errors'], {})
        
        self.assertIn('username', summary['cleaned_values'])
        self.assertEqual(summary['cleaned_values']['username'], 'alice')
        
        self.assertIn('username', summary['active_filters'])
        self.assertEqual(summary['active_filters']['username']['value'], 'alice')
        self.assertEqual(summary['active_filters']['username']['field_name'], 'username')
        self.assertEqual(summary['active_filters']['username']['lookup_expr'], 'exact')
    
    def test_summary_bound_invalid(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['status']
        
        f = TestFilter({'status': 'invalid_choice'})
        summary = f.summary
        
        self.assertTrue(summary['is_bound'])
        self.assertFalse(summary['is_valid'])
        self.assertEqual(summary['count'], 3)
        
        self.assertIn('status', summary['errors'])
        self.assertGreater(len(summary['errors']['status']), 0)
        
        self.assertEqual(summary['cleaned_values'], {})
        self.assertEqual(summary['active_filters'], {})
    
    def test_summary_multiple_filters(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username', 'status', 'is_active']
        
        f = TestFilter({'is_active': 'True'})
        summary = f.summary
        
        self.assertEqual(summary['count'], 2)
        self.assertIn('is_active', summary['active_filters'])
        self.assertNotIn('username', summary['active_filters'])
        self.assertNotIn('status', summary['active_filters'])
    
    def test_summary_empty_values_not_active(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username', 'status']
        
        f = TestFilter({'username': '', 'status': ''})
        summary = f.summary
        
        self.assertTrue(summary['is_valid'])
        self.assertEqual(summary['count'], 3)
        self.assertEqual(summary['active_filters'], {})
    
    def test_summary_null_values_not_active(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['is_active']
        
        f = TestFilter({'is_active': ''})
        summary = f.summary
        
        self.assertEqual(summary['active_filters'], {})
    
    def test_summary_available_filters_metadata(self):
        class TestFilter(FilterSet):
            custom_filter = filters.CharFilter(
                method='custom_method',
                label='Custom Search',
                exclude=True,
                distinct=True
            )
            
            class Meta:
                model = User
                fields = ['username', 'custom_filter']
            
            def custom_method(self, qs, name, value):
                return qs
        
        f = TestFilter()
        summary = f.summary
        
        username_info = summary['available_filters']['username']
        self.assertEqual(username_info['field_name'], 'username')
        self.assertEqual(username_info['lookup_expr'], 'exact')
        self.assertEqual(username_info['label'], 'Username')
        self.assertIsNone(username_info['method'])
        self.assertFalse(username_info['exclude'])
        self.assertFalse(username_info['distinct'])
        
        custom_info = summary['available_filters']['custom_filter']
        self.assertEqual(custom_info['field_name'], 'custom_filter')
        self.assertEqual(custom_info['label'], 'Custom Search')
        self.assertEqual(custom_info['method'], 'custom_method')
        self.assertTrue(custom_info['exclude'])
        self.assertTrue(custom_info['distinct'])
    
    def test_summary_json_serializable(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username', 'status']
        
        f = TestFilter({'username': 'alice'})
        summary = f.summary
        
        json_str = json.dumps(summary, default=str)
        self.assertIsInstance(json_str, str)
        
        parsed = json.loads(json_str)
        self.assertEqual(parsed['is_bound'], True)
        self.assertEqual(parsed['count'], 1)
        self.assertIn('username', parsed['active_filters'])
    
    def test_summary_caching(self):
        class TestFilter(FilterSet):
            class Meta:
                model = User
                fields = ['username']
        
        f = TestFilter({'username': 'alice'})
        summary1 = f.summary
        summary2 = f.summary
        
        self.assertIs(summary1, summary2)
    
    def test_summary_with_method_filter(self):
        class TestFilter(FilterSet):
            search = filters.CharFilter(method='search_filter')
            
            class Meta:
                model = User
                fields = ['search']
            
            def search_filter(self, qs, name, value):
                return qs.filter(username__icontains=value)
        
        f = TestFilter({'search': 'li'})
        summary = f.summary
        
        self.assertTrue(summary['is_valid'])
        self.assertEqual(summary['count'], 2)
        
        self.assertIn('search', summary['active_filters'])
        self.assertEqual(summary['active_filters']['search']['value'], 'li')
        self.assertEqual(summary['available_filters']['search']['method'], 'search_filter')
    
    def test_summary_with_range_lookups(self):
        Book.objects.create(title='Book1', price=Decimal('10.00'), average_rating=4.0)
        Book.objects.create(title='Book2', price=Decimal('20.00'), average_rating=4.5)
        Book.objects.create(title='Book3', price=Decimal('30.00'), average_rating=5.0)
        
        class BookFilter(FilterSet):
            class Meta:
                model = Book
                fields = {
                    'price': ['gte', 'lte'],
                }
        
        f = BookFilter({'price__gte': '15', 'price__lte': '25'})
        summary = f.summary
        
        self.assertTrue(summary['is_valid'])
        self.assertEqual(summary['count'], 1)
        
        self.assertIn('price__gte', summary['active_filters'])
        self.assertIn('price__lte', summary['active_filters'])
        
        self.assertEqual(summary['active_filters']['price__gte']['lookup_expr'], 'gte')
        self.assertEqual(summary['active_filters']['price__lte']['lookup_expr'], 'lte')


class SummarySerializationTests(TestCase):
    
    def setUp(self):
        class TestFilterSet(FilterSet):
            class Meta:
                model = User
                fields = ['username']
        
        self.filterset = TestFilterSet()
    
    def test_serialize_string(self):
        result = self.filterset._serialize_value('test_string')
        self.assertEqual(result, 'test_string')
    
    def test_serialize_decimal(self):
        result = self.filterset._serialize_value(Decimal('10.50'))
        self.assertEqual(result, Decimal('10.50'))
    
    def test_serialize_date(self):
        d = date(2023, 5, 15)
        result = self.filterset._serialize_value(d)
        self.assertEqual(result, '2023-05-15')
    
    def test_serialize_datetime(self):
        dt = datetime(2023, 5, 15, 14, 30, 0)
        result = self.filterset._serialize_value(dt)
        self.assertEqual(result, '2023-05-15T14:30:00')
    
    def test_serialize_time(self):
        t = time(14, 30, 0)
        result = self.filterset._serialize_value(t)
        self.assertEqual(result, '14:30:00')
    
    def test_serialize_timedelta(self):
        td = timedelta(days=1, hours=2, minutes=30)
        result = self.filterset._serialize_value(td)
        self.assertEqual(result, '1 day, 2:30:00')
    
    def test_serialize_uuid(self):
        u = UUID('12345678-1234-5678-1234-567812345678')
        result = self.filterset._serialize_value(u)
        self.assertEqual(result, '12345678-1234-5678-1234-567812345678')
    
    def test_serialize_list(self):
        result = self.filterset._serialize_value(['a', 'b', 'c'])
        self.assertEqual(result, ['a', 'b', 'c'])
    
    def test_serialize_tuple(self):
        result = self.filterset._serialize_value(('a', 'b'))
        self.assertEqual(result, ['a', 'b'])
    
    def test_serialize_nested_list(self):
        result = self.filterset._serialize_value([['a', 'b'], ['c', 'd']])
        self.assertEqual(result, [['a', 'b'], ['c', 'd']])
    
    def test_serialize_model_instance(self):
        user = User.objects.create(
            username='testuser',
            first_name='Test',
            last_name='User',
            status=0
        )
        result = self.filterset._serialize_value(user)
        self.assertEqual(result, user.pk)
