from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Restaurant, MenuItem, Review, Order, OrderItem, Notification, Coupon

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=5)

    class Meta:
        model = User
        fields = [
            'id', 'role', 'username', 'email', 'password', 'phone',
            'restaurant_name', 'owner_name', 'address', 'city',
            'saved_address', 'saved_lat', 'saved_lng',
            'vehicle_number', 'verification_status',
            'doc_photo', 'doc_license', 'doc_rc', 'doc_aadhar',
        ]
        read_only_fields = ['id', 'verification_status']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)  # hashes the password automatically
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'role', 'username', 'email', 'phone',
            'restaurant_name', 'owner_name', 'address', 'city',
            'saved_address', 'saved_lat', 'saved_lng',
            'vehicle_number', 'verification_status',
            'doc_photo', 'doc_license', 'doc_rc', 'doc_aadhar',
        ]


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = [
            'id', 'restaurant', 'name_en', 'name_hi', 'name_te', 'name_ta',
            'name_kn', 'name_ml', 'category', 'price', 'image',
            'is_veg', 'is_available', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'restaurant']
class CouponSerializer(serializers.ModelSerializer):
       class Meta:
           model = Coupon
           fields = ['id', 'restaurant', 'code', 'discount_value', 'valid_until', 'status', 'created_at']
           read_only_fields = ['id', 'restaurant', 'created_at']

class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['id', 'restaurant', 'user', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class RestaurantSerializer(serializers.ModelSerializer):
    menu_items = MenuItemSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)

    class Meta:
        model = Restaurant
        fields = [
            'id', 'owner', 'name_en', 'name_hi', 'name_te', 'name_ta',
            'name_kn', 'name_ml', 'address', 'city', 'chef',
            'opening_time', 'closing_time', 'timing', 'img',
            'rate', 'ratings_count', 'status', 'created_at', 'updated_at',
            'menu_items', 'reviews'
        ]
        read_only_fields = ['id', 'owner', 'status', 'rate', 'ratings_count', 'created_at', 'updated_at']


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'menu_item', 'name_en', 'price', 'quantity']
        read_only_fields = ['id', 'name_en', 'price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'customer', 'restaurant', 'delivery_partner', 'status',
            'delivery_address', 'delivery_lat', 'delivery_lng',
            'subtotal', 'delivery_fee', 'discount', 'total',
            'coupon_code', 'created_at', 'updated_at', 'items'
        ]
        read_only_fields = [
            'id', 'customer', 'delivery_partner', 'status',
            'subtotal', 'delivery_fee', 'discount', 'total',
            'created_at', 'updated_at'
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'message', 'is_read', 'created_at']