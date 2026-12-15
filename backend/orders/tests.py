import stripe
from unittest.mock import patch
from django.test import TestCase
from products.models import Product
from cart.models import Cart, CartItem
from users.models import User, CustomUserManager
from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase
from datetime import date
from uuid import uuid4
from .services import create_order, webhook
from .models import OrderItem, Order
# Create your tests here.


class CreateOrderTests(TestCase):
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
        cls.guest_data = {
            'email': 'g@g.com',
            'first_name': 'name1',
            'last_name': 'name2'
        }
        cls.product1 = Product.objects.create(name='product1', description='description1', price=225)
        cls.product2 = Product.objects.create(name='product2', description='description2', price=300)
        cls.cart_guest = Cart.objects.create(session_id=uuid4())
        cls.cart_user = Cart.objects.create(user=cls.user)
        cls.address = {
                "city": "city1",
                "country": "PL",
                "address_line1": "address_line11",
                "postal_code": "62-300"
            }
        cls.validated_data = {
            'address': cls.address
        }
        CartItem.objects.create(cart=cls.cart_guest, product=cls.product1, quantity=2)
        CartItem.objects.create(cart=cls.cart_user, product=cls.product1, quantity=2)
        CartItem.objects.create(cart=cls.cart_guest, product=cls.product2, quantity=3)
        CartItem.objects.create(cart=cls.cart_user, product=cls.product2, quantity=3)
    
    def test_create_order_user(self):
        order = create_order(validated_data=self.validated_data, cart=self.cart_user, user=self.user)
        order_item = order.items.get(product=self.product1)

        self.cart_user.refresh_from_db()
        
        self.assertIsNotNone(order.pk)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.email, self.user.email)
        self.assertEqual(order.total, 1350)
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.price, 225)
        self.assertEqual(order_item.name, 'product1')
        self.assertEqual(order.items.count(), 2)
        self.assertFalse(self.cart_user.is_active)
        
        for (key, value) in self.address.items():
            with self.subTest(tested_address_data=key):
                self.assertEqual(getattr(order.address, key), value)
            
    def test_create_order_guest(self):
        guest_validated_data = {**self.validated_data, **self.guest_data}
        
        order = create_order(validated_data=guest_validated_data, cart=self.cart_guest)
        self.cart_guest.refresh_from_db()
        
        self.assertIsNone(order.user)
        self.assertEqual(order.email, guest_validated_data['email'])
        self.assertEqual(order.first_name, guest_validated_data['first_name'])
        self.assertEqual(order.last_name, guest_validated_data['last_name'])
        self.assertFalse(self.cart_guest.is_active)
        
        for (key, value) in self.address.items():
            with self.subTest(tested_address_data=key):
                self.assertEqual(getattr(order.address, key), value)
        
    def test_create_order_no_cart(self):
        with self.assertRaises(ValidationError):
            create_order(validated_data=self.validated_data, cart=None, user=self.user)
        
        self.assertEqual(Order.objects.count(), 0)
            
    def test_create_order_empty_cart(self):
        cart3 = Cart.objects.create(user=self.user)
        with self.assertRaises(ValidationError):
            create_order(validated_data=self.validated_data, cart=cart3, user=self.user)

        self.assertEqual(Order.objects.count(), 0)


class CreateOrderViewTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('orders-create')
        cls.user = User.objects.create_user(
            email='g@g.com', 
            password='zaq1@WSX!', 
            first_name='name1', 
            last_name='name2',
            phone_number="+48665512312", 
            date_of_birth=date(1990, 10, 15)
        )
        cls.guest_data = {
            'email': 'g@g.com',
            'first_name': 'name1',
            'last_name': 'name2'
        }
        cls.address = {
                "city": "city1",
                "country": "PL",
                "address_line1": "address_line11",
                "postal_code": "62-300"
            }
        cls.cart_guest = Cart.objects.create(session_id=uuid4())
        cls.cart_user = Cart.objects.create(user=cls.user)
        cls.product1 = Product.objects.create(name='product1', description='description1', price=225)
        cls.product2 = Product.objects.create(name='product2', description='description2', price=300)
        CartItem.objects.create(cart=cls.cart_guest, product=cls.product1, quantity=2)
        CartItem.objects.create(cart=cls.cart_user, product=cls.product1, quantity=2)
        CartItem.objects.create(cart=cls.cart_guest, product=cls.product2, quantity=3)
        CartItem.objects.create(cart=cls.cart_user, product=cls.product2, quantity=3)
                
    @patch('orders.views.services.create_checkout_session')
    def test_success_guest(self, mock_session):
        mock_session.return_value.id = 'cs_test_1'
        mock_session.return_value.url = 'https://stripe.test/pay'
        data = {
            **self.guest_data, 'address': {**self.address}
        }
        self.client.cookies['GUEST_CART_ID'] = str(self.cart_guest.session_id)
        
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(stripe_payment_id=mock_session.return_value.id)
        self.assertEqual(response.data['stripe_payment_id'], mock_session.return_value.id)
        self.assertEqual(response.data['checkout_url'], mock_session.return_value.url)
        self.assertIsNone(order.user)
        self.assertEqual(order.total, 1350)
        
    @patch('orders.views.services.create_checkout_session')
    def test_success_user(self, mock_session):
        mock_session.return_value.id = 'cs_test_1'
        mock_session.return_value.url = 'https://stripe.test/pay'
        data = {
            'address': {**self.address}
        }
        self.client.force_authenticate(user=self.user)
        
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(user=self.user)
        self.assertEqual(response.data['stripe_payment_id'], mock_session.return_value.id)
        self.assertEqual(response.data['checkout_url'], mock_session.return_value.url)
        self.assertEqual(order.total, 1350)

    @patch('orders.views.services.create_checkout_session')
    def test_empty_cart_guest(self, mock_session):
        mock_session.return_value.id = 'cs_test_1'
        mock_session.return_value.url = 'https://stripe.test/pay'
        data = {**self.guest_data, 'address': {**self.address}}
        self.client.cookies['GUEST_CART_ID'] = str(self.cart_guest.session_id)
        
        CartItem.objects.filter(cart=self.cart_guest).delete()
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
        mock_session.assert_not_called()
  
    @patch('orders.views.services.create_checkout_session')
    def test_no_email_guest(self, mock_session):
        mock_session.return_value.id = 'cs_test_1'
        mock_session.return_value.url = 'https://stripe.test/pay'
        data = {
            'first_name': 'name1',
            'last_name': 'name2', 
            'address': {**self.address}
        }
        self.client.cookies['GUEST_CART_ID'] = str(self.cart_guest.session_id)
        
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
        self.assertIn('email', response.data)
        self.assertEqual(list(response.data), ['email'])
        mock_session.assert_not_called()
        
        
class WebhookTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.order = Order.objects.create(
            status=Order.Status.PENDING,
            stripe_payment_id='cs_test_1',
            total=200
        )
    
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_payment_intent_succeeded(self, mock_construct):
        mock_construct.return_value = {
            'data': {
                'object': {
                    'payment_details': {
                        'order_reference': 'cs_test_1'
                    }
                }
            },
            'type': 'payment_intent.succeeded'
        }
        
        webhook('x','x')
        self.order.refresh_from_db()
        
        self.assertEqual(self.order.status, Order.Status.PAID)
        
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_checkout_session_expired(self, mock_construct):
        mock_construct.return_value = {
            'data': {
                'object': {
                    'id': 'cs_test_1'
                    }
                },
            'type': 'checkout.session.expired'
        }
        
        webhook('x','x')
        self.order.refresh_from_db()
        
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_event_type_unknown(self, mock_construct):
        mock_construct.return_value = {
            'data': {
                'object': {
                    'id': 'cs_test_1'
                    }
                },
            'type': 'charge.refunded'
        }
        
        webhook('x','x')
        self.order.refresh_from_db()
        
        self.assertEqual(self.order.status, Order.Status.PENDING)
        
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_invalid_payload(self, mock_construct):
        mock_construct.side_effect = ValueError("Invalid payload")
        
        with self.assertRaises(ValidationError):
            webhook('x','x')
        self.order.refresh_from_db()

        self.assertEqual(self.order.status, Order.Status.PENDING)
        
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_invalid_signature(self, mock_construct):
        mock_construct.side_effect = stripe.SignatureVerificationError("Invalid signature", 'x')
        
        with self.assertRaises(ValidationError):
            webhook('x','x')
        self.order.refresh_from_db()

        self.assertEqual(self.order.status, Order.Status.PENDING)
        
        
    @patch('orders.services.stripe.Webhook.construct_event')
    def test_already_paid_order(self, mock_construct):
        mock_construct.return_value = {
            'data': {
                'object': {
                    'id': 'cs_test_1'
                    }
                },
            'type': 'checkout.session.expired'
        }
        
        Order.objects.filter(pk=self.order.pk).update(status=Order.Status.PAID)

        webhook('x','x')
        self.order.refresh_from_db()
        
        self.assertEqual(self.order.status, Order.Status.PAID)