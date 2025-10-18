from django.test import TestCase
from .models import Customer, Loan

class BasicTests(TestCase):
    def test_customer_creation(self):
        c = Customer.objects.create(first_name='A', last_name='B', phone_number='123', monthly_salary=10000, approved_limit=360000)
        self.assertTrue(c.customer_id)
