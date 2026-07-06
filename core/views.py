from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model, authenticate

from .serializers import RegisterSerializer, UserSerializer, RestaurantSerializer, MenuItemSerializer, OrderSerializer, NotificationSerializer, ReviewSerializer, CouponSerializer
from .models import Restaurant, MenuItem, Order, OrderItem, Notification, Review, Coupon

User = get_user_model()


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


# ---------------- AUTH ----------------

@api_view(['POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        tokens = get_tokens_for_user(user)
        return Response({
            'token': tokens['access'],
            'refresh': tokens['refresh'],
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    email = request.data.get('email')
    password = request.data.get('password')

    try:
        user_obj = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({'message': 'Invalid email or password'}, status=status.HTTP_401_UNAUTHORIZED)

    user = authenticate(username=user_obj.username, password=password)
    if user is None:
        return Response({'message': 'Invalid email or password'}, status=status.HTTP_401_UNAUTHORIZED)

    if user.role == 'delivery' and user.verification_status != 'Online':
        return Response({
            'message': f'Your application is {user.verification_status}. You cannot log in until approved.',
            'verification_status': user.verification_status
        }, status=status.HTTP_403_FORBIDDEN)

    tokens = get_tokens_for_user(user)
    return Response({
        'token': tokens['access'],
        'refresh': tokens['refresh'],
        'user': UserSerializer(user).data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_me(request):
    return Response({'user': UserSerializer(request.user).data})


# ---------------- RESTAURANTS ----------------

@api_view(['GET'])
@permission_classes([AllowAny])
def list_restaurants(request):
    restaurants = Restaurant.objects.filter(status='Approved')

    city = request.query_params.get('city')
    if city:
        restaurants = restaurants.filter(city=city)

    min_rating = request.query_params.get('minRating')
    if min_rating:
        restaurants = restaurants.filter(rate__gte=float(min_rating))

    serializer = RestaurantSerializer(restaurants, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_restaurant(request, pk):
    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(RestaurantSerializer(restaurant).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_restaurant(request):
    if request.user.role != 'restaurant':
        return Response({'message': 'Only restaurant accounts can create restaurants'}, status=status.HTTP_403_FORBIDDEN)

    serializer = RestaurantSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(owner=request.user, status='Pending')
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_restaurant(request):
    if request.user.role != 'restaurant':
        return Response({'message': 'Only restaurant accounts can access this'}, status=status.HTTP_403_FORBIDDEN)
    restaurant = Restaurant.objects.filter(owner=request.user).order_by('id').first()
    if restaurant is None:
        return Response({'message': 'No restaurant found for this account'}, status=status.HTTP_404_NOT_FOUND)
    return Response(RestaurantSerializer(restaurant).data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_restaurant(request, pk):
    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    if restaurant.owner_id != request.user.id:
        return Response({'message': 'Not your restaurant'}, status=status.HTTP_403_FORBIDDEN)

    serializer = RestaurantSerializer(restaurant, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_menu(request, pk):
    items = MenuItem.objects.filter(restaurant_id=pk, is_available=True)
    return Response(MenuItemSerializer(items, many=True).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_menu_item(request, pk):
    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    if restaurant.owner_id != request.user.id:
        return Response({'message': 'Not your restaurant'}, status=status.HTTP_403_FORBIDDEN)

    serializer = MenuItemSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(restaurant=restaurant)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_menu_item(request, pk):
    try:
        item = MenuItem.objects.get(pk=pk)
    except MenuItem.DoesNotExist:
        return Response({'message': 'Menu item not found'}, status=status.HTTP_404_NOT_FOUND)

    if item.restaurant.owner_id != request.user.id:
        return Response({'message': 'Not your menu item'}, status=status.HTTP_403_FORBIDDEN)

    serializer = MenuItemSerializer(item, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_menu_item(request, pk):
    try:
        item = MenuItem.objects.get(pk=pk)
    except MenuItem.DoesNotExist:
        return Response({'message': 'Menu item not found'}, status=status.HTTP_404_NOT_FOUND)

    if item.restaurant.owner_id != request.user.id:
        return Response({'message': 'Not your menu item'}, status=status.HTTP_403_FORBIDDEN)

    item.delete()
    return Response({'message': 'Menu item deleted'})


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def approve_restaurant(request, pk):
    if request.user.role != 'admin':
        return Response({'message': 'Only admins can approve restaurants'}, status=status.HTTP_403_FORBIDDEN)

    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    restaurant.status = 'Approved'
    restaurant.save()
    return Response(RestaurantSerializer(restaurant).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def reject_restaurant(request, pk):
    if request.user.role != 'admin':
        return Response({'message': 'Only admins can reject restaurants'}, status=status.HTTP_403_FORBIDDEN)

    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    restaurant.status = 'Rejected'
    restaurant.save()

    Notification.objects.create(
        user=restaurant.owner,
        message=f'Your restaurant "{restaurant.name_en}" application was rejected.'
    )

    return Response(RestaurantSerializer(restaurant).data)

# ---------------- ORDERS ----------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_order(request):
    if request.user.role != 'customer':
        return Response({'message': 'Only customers can place orders'}, status=status.HTTP_403_FORBIDDEN)

    restaurant_id = request.data.get('restaurant_id')
    delivery_address = request.data.get('delivery_address')
    items_data = request.data.get('items', [])

    if not restaurant_id or not delivery_address or not items_data:
        return Response({'message': 'restaurant_id, delivery_address, and items are required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        restaurant = Restaurant.objects.get(pk=restaurant_id, status='Approved')
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    subtotal = 0
    order_items = []
    for entry in items_data:
        menu_item_id = entry.get('menu_item_id')
        quantity = int(entry.get('quantity', 1))
        try:
            menu_item = MenuItem.objects.get(pk=menu_item_id, restaurant=restaurant, is_available=True)
        except MenuItem.DoesNotExist:
            return Response({'message': f'Menu item {menu_item_id} not found or unavailable'}, status=status.HTTP_400_BAD_REQUEST)

        line_total = menu_item.price * quantity
        subtotal += line_total
        order_items.append({
            'menu_item': menu_item,
            'name_en': menu_item.name_en,
            'price': menu_item.price,
            'quantity': quantity,
        })

    delivery_fee = 30
    discount = 0
    total = subtotal + delivery_fee - discount

    order = Order.objects.create(
        customer=request.user,
        restaurant=restaurant,
        delivery_address=delivery_address,
        delivery_lat=request.data.get('delivery_lat'),
        delivery_lng=request.data.get('delivery_lng'),
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        discount=discount,
        total=total,
        coupon_code=request.data.get('coupon_code'),
    )

    for item in order_items:
        OrderItem.objects.create(order=order, **item)

    return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_orders(request):
    if request.user.role == 'customer':
        orders = Order.objects.filter(customer=request.user)
    elif request.user.role == 'restaurant':
        orders = Order.objects.filter(restaurant__owner=request.user)
    elif request.user.role == 'delivery':
        orders = Order.objects.filter(delivery_partner=request.user)
    else:
        orders = Order.objects.all()

    return Response(OrderSerializer(orders, many=True).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_order(request, pk):
    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'message': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

    is_customer = order.customer_id == request.user.id
    is_restaurant_owner = order.restaurant.owner_id == request.user.id
    is_delivery_partner = order.delivery_partner_id == request.user.id

    if not (is_customer or is_restaurant_owner or is_delivery_partner or request.user.role == 'admin'):
        return Response({'message': 'Not your order'}, status=status.HTTP_403_FORBIDDEN)

    return Response(OrderSerializer(order).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_order_status(request, pk):
    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'message': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

    new_status = request.data.get('status')
    valid_statuses = [c[0] for c in Order.STATUS_CHOICES]
    if new_status not in valid_statuses:
        return Response({'message': f'Invalid status. Must be one of {valid_statuses}'}, status=status.HTTP_400_BAD_REQUEST)

    is_restaurant_owner = order.restaurant.owner_id == request.user.id
    is_delivery_partner = order.delivery_partner_id == request.user.id

    if not (is_restaurant_owner or is_delivery_partner):
        return Response({'message': 'Not authorized to update this order'}, status=status.HTTP_403_FORBIDDEN)

    order.status = new_status
    order.save()
    return Response(OrderSerializer(order).data)


# ---------------- DELIVERY PARTNER: AVAILABLE ORDERS + ASSIGNMENT ----------------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_available_orders(request):
    if request.user.role != 'delivery':
        return Response({'message': 'Only delivery partners can view available orders'}, status=status.HTTP_403_FORBIDDEN)

    orders = Order.objects.filter(
        status='Ready',
        delivery_partner__isnull=True,
    )

    if request.user.city:
        orders = orders.filter(restaurant__city=request.user.city)

    return Response(OrderSerializer(orders, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def assign_delivery_partner(request, pk):
    if request.user.role != 'delivery':
        return Response({'message': 'Only delivery partners can accept orders'}, status=status.HTTP_403_FORBIDDEN)

    if request.user.verification_status != 'Online':
        return Response({'message': 'You must be verified and online to accept orders'}, status=status.HTTP_403_FORBIDDEN)

    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'message': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

    if order.delivery_partner_id is not None:
        return Response({'message': 'Order already has a delivery partner'}, status=status.HTTP_400_BAD_REQUEST)

    if order.status != 'Ready':
        return Response({'message': 'Order is not ready for pickup yet'}, status=status.HTTP_400_BAD_REQUEST)

    order.delivery_partner = request.user
    order.status = 'OutForDelivery'
    order.save()
    return Response(OrderSerializer(order).data)


# ---------------- REVIEWS ----------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_review(request, pk):
    if request.user.role != 'customer':
        return Response({'message': 'Only customers can leave reviews'}, status=status.HTTP_403_FORBIDDEN)

    try:
        restaurant = Restaurant.objects.get(pk=pk)
    except Restaurant.DoesNotExist:
        return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

    has_ordered = Order.objects.filter(
        customer=request.user, restaurant=restaurant, status='Delivered'
    ).exists()
    if not has_ordered:
        return Response({'message': 'You can only review restaurants you have ordered from'}, status=status.HTTP_403_FORBIDDEN)

    if Review.objects.filter(restaurant=restaurant, user=request.user).exists():
        return Response({'message': 'You have already reviewed this restaurant'}, status=status.HTTP_400_BAD_REQUEST)

    rating = request.data.get('rating')
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return Response({'message': 'rating must be an integer'}, status=status.HTTP_400_BAD_REQUEST)

    if rating < 1 or rating > 5:
        return Response({'message': 'rating must be between 1 and 5'}, status=status.HTTP_400_BAD_REQUEST)

    review = Review.objects.create(
        restaurant=restaurant,
        user=request.user,
        rating=rating,
        comment=request.data.get('comment', ''),
    )

    all_ratings = Review.objects.filter(restaurant=restaurant).values_list('rating', flat=True)
    restaurant.ratings_count = len(all_ratings)
    restaurant.rate = round(sum(all_ratings) / len(all_ratings), 2)
    restaurant.save()

    return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


# ---------------- DELIVERY PARTNER APPROVAL (admin only) ----------------

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def verify_delivery_partner(request, user_id):
    if request.user.role != 'admin':
        return Response({'message': 'Only admins can do this'}, status=status.HTTP_403_FORBIDDEN)

    try:
        partner = User.objects.get(id=user_id, role='delivery')
    except User.DoesNotExist:
        return Response({'message': 'Delivery partner not found'}, status=status.HTTP_404_NOT_FOUND)

    new_status = request.data.get('verification_status')
    if new_status not in ['Online', 'Rejected', 'Pending', 'Offline']:
        return Response({'message': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)

    partner.verification_status = new_status
    partner.save()

    if new_status == 'Online':
        Notification.objects.create(user=partner, message='Your delivery partner application has been approved! You can now log in.')
    elif new_status == 'Rejected':
        Notification.objects.create(user=partner, message='Your delivery partner application was rejected.')

    return Response({'user': UserSerializer(partner).data})


# GET /api/admin/delivery-applications  (admin only)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_delivery_applications(request):
    if request.user.role != 'admin':
        return Response({'message': 'Only admins can view this'}, status=status.HTTP_403_FORBIDDEN)

    applicants = User.objects.filter(role='delivery')
    return Response(UserSerializer(applicants, many=True).data)
# ---------------- COUPONS ----------------

   @api_view(['GET'])
   @permission_classes([IsAuthenticated])
   def list_coupons(request, pk):
       try:
           restaurant = Restaurant.objects.get(pk=pk)
       except Restaurant.DoesNotExist:
           return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

       if restaurant.owner_id != request.user.id:
           return Response({'message': 'Not your restaurant'}, status=status.HTTP_403_FORBIDDEN)

       coupons = Coupon.objects.filter(restaurant=restaurant)
       return Response(CouponSerializer(coupons, many=True).data)


   @api_view(['POST'])
   @permission_classes([IsAuthenticated])
   def add_coupon(request, pk):
       try:
           restaurant = Restaurant.objects.get(pk=pk)
       except Restaurant.DoesNotExist:
           return Response({'message': 'Restaurant not found'}, status=status.HTTP_404_NOT_FOUND)

       if restaurant.owner_id != request.user.id:
           return Response({'message': 'Not your restaurant'}, status=status.HTTP_403_FORBIDDEN)

       serializer = CouponSerializer(data=request.data)
       if serializer.is_valid():
           serializer.save(restaurant=restaurant)
           return Response(serializer.data, status=status.HTTP_201_CREATED)
       return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


   @api_view(['PUT'])
   @permission_classes([IsAuthenticated])
   def update_coupon(request, pk):
       try:
           coupon = Coupon.objects.get(pk=pk)
       except Coupon.DoesNotExist:
           return Response({'message': 'Coupon not found'}, status=status.HTTP_404_NOT_FOUND)

       if coupon.restaurant.owner_id != request.user.id:
           return Response({'message': 'Not your coupon'}, status=status.HTTP_403_FORBIDDEN)

       serializer = CouponSerializer(coupon, data=request.data, partial=True)
       if serializer.is_valid():
           serializer.save()
           return Response(serializer.data)
       return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


   @api_view(['DELETE'])
   @permission_classes([IsAuthenticated])
   def delete_coupon(request, pk):
       try:
           coupon = Coupon.objects.get(pk=pk)
       except Coupon.DoesNotExist:
           return Response({'message': 'Coupon not found'}, status=status.HTTP_404_NOT_FOUND)

       if coupon.restaurant.owner_id != request.user.id:
           return Response({'message': 'Not your coupon'}, status=status.HTTP_403_FORBIDDEN)

       coupon.delete()
       return Response({'message': 'Coupon deleted'})

# ---------------- NOTIFICATIONS ----------------
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_notifications(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return Response(NotificationSerializer(notifications, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, pk):
    try:
        notification = Notification.objects.get(pk=pk, user=request.user)
    except Notification.DoesNotExist:
        return Response({'message': 'Notification not found'}, status=status.HTTP_404_NOT_FOUND)

    notification.is_read = True
    notification.save()
    return Response(NotificationSerializer(notification).data)