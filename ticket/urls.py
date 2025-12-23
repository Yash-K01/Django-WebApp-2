from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('terms-conditions/', views.terms_conditions, name='terms_conditions'),
    
    # Authentication URLs
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    
    # Ticket booking URLs
    path('routes/', views.routes, name='routes'),
    path('get-destinations/', views.get_destinations, name='get_destinations'),
    path('get-routes/', views.get_routes, name='get_routes'),
    path('seat-selection/<int:schedule_id>/', views.seat_selection, name='seat_selection'),
    path('payment/<int:booking_id>/', views.payment, name='payment'),
    path('razorpay-webhook/', views.razorpay_webhook, name='razorpay_webhook'),
    path('ticket/<int:booking_id>/', views.ticket_view, name='ticket_view'),
    path('my-tickets/', views.my_tickets, name='my_tickets'),
    path('cancel-ticket/<int:booking_id>/', views.cancel_ticket, name='cancel_ticket'),
    
    # API endpoint
    path('get-cities/', views.get_cities, name='get_cities'),
]
