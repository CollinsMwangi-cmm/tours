# main/urls.py
from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    path('', views.home, name='home'),
    path('tours/', views.tour_list, name='tour_list'),
    path('tour/<slug:slug>/', views.tour_detail, name='tour_detail'),
    path('payment-method/', views.payment_method_select, name='payment_method_select'),
    path('tours/', views.tour_list, name='tour_list'),
    path('tour/<slug:slug>/', views.tour_detail, name='tour_detail'),
    path('safari-tours/', views.safari_tours, name='safari_tours'),   # <-- ADD THIS LINE
    path('national-parks/', views.national_parks, name='national_parks'),
    path('national-park/<slug:slug>/', views.national_park_detail, name='national_park_detail'),
    # Payment URLs now require booking_id
    path('payment/credit-card/<int:booking_id>/', views.payment_credit_card, name='payment_credit_card'),
    path('payment/mpesa/<int:booking_id>/', views.payment_mpesa, name='payment_mpesa'),
    path('payment/paypal/<int:booking_id>/', views.payment_paypal, name='payment_paypal'),
    path('payment/bank-transfer/<int:booking_id>/', views.payment_bank_transfer, name='payment_bank_transfer'),
    path('booking/confirmation/<int:booking_id>/', views.booking_confirmation, name='booking_confirmation'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('db-check/', views.db_check),



       # M-Pesa
    path('mpesa/initiate/<int:booking_id>/', views.initiate_mpesa_payment, name='initiate_mpesa_payment'),
    path('mpesa/status/<int:booking_id>/', views.payment_status, name='payment_status'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),

    # Stripe
    path('stripe/create-session/<int:booking_id>/', views.create_stripe_checkout_session, name='create_stripe_checkout_session'),
    path('stripe/success/<int:booking_id>/', views.stripe_success, name='stripe_success'),
    path('stripe/cancel/<int:booking_id>/', views.stripe_cancel, name='stripe_cancel'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),

  
   
]