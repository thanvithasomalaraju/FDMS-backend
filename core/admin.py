from django.contrib import admin
from .models import User, Restaurant, MenuItem, Order, OrderItem, Notification, Review


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'role', 'verification_status')
    list_filter = ('role', 'verification_status')
    search_fields = ('username', 'email')


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('id', 'name_en', 'owner', 'status', 'rate')
    list_filter = ('status',)
    search_fields = ('name_en',)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'name_en', 'restaurant', 'price', 'category', 'is_available')
    list_filter = ('category', 'is_available')
    search_fields = ('name_en',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'restaurant', 'status', 'total', 'created_at')
    list_filter = ('status',)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'name_en', 'price', 'quantity')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'message', 'is_read', 'created_at')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'restaurant', 'user', 'rating', 'created_at')