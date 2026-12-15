
from django.db import models
from django.db.models import Sum, F
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator 
from products.models import Product
# Create your models here.


class Cart(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='carts')
    session_id = models.UUIDField(null=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def total(self):
        result = self.items.aggregate(
            total_price = Sum(F('quantity') * F('product__price'))
        )

        return result['total_price'] or 0
    
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(user__isnull=False) & models.Q(session_id__isnull=True) | models.Q(user__isnull=True) & models.Q(session_id__isnull=False)),
                name='cart_has_exactly_one_owner',
                violation_error_message='Cart must belong to either a user or a guest session'
            )
        ]


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, blank=False, null=False, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=False, related_name="cart_item")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['id']