from datetime import date
from django.test import TestCase
from django.db import IntegrityError, transaction
from uuid import uuid4
from . import models
from users.models import User
# Create your tests here.

class CreateCartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='g@g.com', 
            password='zaq1@WSX!', 
            first_name='name1', 
            last_name='name2',
            phone_number="+48665512312", 
            date_of_birth=date(1990, 10, 15)
        )
        
    def test_create_cart_without_owner(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                models.Cart.objects.create()
        
    def test_create_cart_with_user_and_session_id(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                models.Cart.objects.create(user=self.user, session_id=uuid4())