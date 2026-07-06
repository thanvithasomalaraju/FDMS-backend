from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('restaurant', 'Restaurant'),
        ('delivery', 'Delivery'),
        ('admin', 'Admin'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)

    restaurant_name = models.CharField(max_length=200, blank=True, null=True)
    owner_name = models.CharField(max_length=200, blank=True, null=True)
    address = models.CharField(max_length=300, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)

    saved_address = models.CharField(max_length=300, blank=True, null=True)
    saved_lat = models.FloatField(blank=True, null=True)
    saved_lng = models.FloatField(blank=True, null=True)

    vehicle_number = models.CharField(max_length=50, blank=True, null=True)
    doc_photo = models.FileField(upload_to='delivery_docs/', blank=True, null=True)
    doc_license = models.FileField(upload_to='delivery_docs/', blank=True, null=True)
    doc_rc = models.FileField(upload_to='delivery_docs/', blank=True, null=True)
    doc_aadhar = models.FileField(upload_to='delivery_docs/', blank=True, null=True)

    VERIFICATION_CHOICES = [
        ('Pending', 'Pending'),
        ('Online', 'Online'),
        ('Offline', 'Offline'),
        ('Rejected', 'Rejected'),
    ]
    verification_status = models.CharField(
        max_length=20, choices=VERIFICATION_CHOICES, default='Pending'
    )

    def __str__(self):
        return f"{self.email} ({self.role})"


class Restaurant(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    owner = models.ForeignKey('User', on_delete=models.CASCADE, related_name='restaurants')

    name_en = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True, null=True)
    name_te = models.CharField(max_length=200, blank=True, null=True)
    name_ta = models.CharField(max_length=200, blank=True, null=True)
    name_kn = models.CharField(max_length=200, blank=True, null=True)
    name_ml = models.CharField(max_length=200, blank=True, null=True)

    address = models.CharField(max_length=300, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    chef = models.CharField(max_length=200, blank=True, null=True)
    opening_time = models.CharField(max_length=20, blank=True, null=True)
    closing_time = models.CharField(max_length=20, blank=True, null=True)
    timing = models.CharField(max_length=100, blank=True, null=True)
    img = models.URLField(blank=True, null=True)

    rate = models.FloatField(default=0)
    ratings_count = models.IntegerField(default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name_en


class Review(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    rating = models.IntegerField()
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class MenuItem(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_items')

    name_en = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True, null=True)
    name_te = models.CharField(max_length=200, blank=True, null=True)
    name_ta = models.CharField(max_length=200, blank=True, null=True)
    name_kn = models.CharField(max_length=200, blank=True, null=True)
    name_ml = models.CharField(max_length=200, blank=True, null=True)

    category = models.CharField(max_length=100, blank=True, null=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    image = models.URLField(blank=True, null=True)
    is_veg = models.BooleanField(default=True)
    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name_en


class Order(models.Model):
    STATUS_CHOICES = [
        ('Placed', 'Placed'),
        ('Accepted', 'Accepted'),
        ('Preparing', 'Preparing'),
        ('Ready', 'Ready'),
        ('OutForDelivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    customer = models.ForeignKey('User', on_delete=models.CASCADE, related_name='orders')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='orders')
    delivery_partner = models.ForeignKey(
        'User', on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries'
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Placed')

    delivery_address = models.CharField(max_length=300)
    delivery_lat = models.FloatField(blank=True, null=True)
    delivery_lng = models.FloatField(blank=True, null=True)

    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    coupon_code = models.CharField(max_length=50, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} - {self.status}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True)
    name_en = models.CharField(max_length=200)  # snapshot in case menu item changes/deleted later
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.name_en}"


class Notification(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=300)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email}: {self.message}"
class Coupon(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='coupons')
    code = models.CharField(max_length=50)
    discount_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    valid_until = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.restaurant.name_en})"