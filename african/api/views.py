from django.shortcuts import render
from .models import *

from django.urls import reverse
from django_daraja.mpesa.core import MpesaClient
import requests
import logging



# main/views.py (corrected stripe_webhook function)

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from .models import Booking, PaymentTransaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Tour, Booking, PaymentTransaction, SliderImage, BlogPost, NationalPark
from .forms import TourBookingForm, PaymentMethodForm, MpesaPaymentForm, PayPalPaymentForm, BankTransferForm
import uuid
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render

# payments/views.py
import json
import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse

from .models import Booking, PaymentTransaction  # Adjust import
# payments/views.py (continued)
import stripe
from django.conf import settings
 # payments/views.py (continued)
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
# africanjungleexplorer/views.py  (or core/views.py)
from django.shortcuts import render, redirect
from django.contrib import messages

from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.core.mail import send_mail
from .forms import ContactForm
from django.shortcuts import render
from .models import SliderImage, Tour, BlogPost 
from django.shortcuts import render, get_object_or_404
from .models import NationalPark

def national_park_detail(request, slug):
    park = get_object_or_404(NationalPark, slug=slug)
    attractions = park.get_attractions_list()  # from your model method
    return render(request, 'main/national_park_detail.html', {
        'park': park,
        'attractions': attractions,
    })








                   # Example: 'blog' app with BlogPost model

def home(request):
    # Fetch all slider images (ordered by newest first)
    sliders = SliderImage.objects.all().order_by('-id')

    # Fetch popular day trips (limit 4)
    popular_trips = Tour.objects.filter(is_popular_day_trip=True)[:4]

    # Fetch multi-day safaris (limit 3)
    multi_day_safaris = Tour.objects.filter(is_multi_day_safari=True)[:3]

    # Fetch published blog posts (limit 3)
    blog_posts = BlogPost.objects.filter(is_published=True)[:3]

    # Build context
    context = {
        'sliders': sliders,
        'popular_trips': popular_trips,
        'multi_day_safaris': multi_day_safaris,
        'blog_posts': blog_posts,
    }

    return render(request, 'main/home.html', context)






@login_required
def payment_status(request, booking_id):
    """View to show the status of a payment."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'main/payment_status.html', {'booking': booking})

@csrf_exempt
def mpesa_callback(request):
    """Callback URL for Safaricom to send payment confirmation."""
    data = json.loads(request.body)

    print("M-Pesa Callback Received:", data)
    # Extract transaction details
    stk_callback = data.get('Body', {}).get('stkCallback', {})
    result_code = stk_callback.get('ResultCode')
    checkout_request_id = stk_callback.get('CheckoutRequestID')

    # Find the MpesaReceiptNumber which prooves payment

    receipt_number = None
    callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
    for item in callback_metadata:
        if item.get('Name') == 'MpesaReceiptNumber':
            receipt_number = item.get('Value')
            
    
    if result_code == 0:
        print(f"Payment successful. Receipt number: {receipt_number}")
        # logic to mark booking.payment_status as 'completed' and save receipt number in payment details
        booking = Booking.objects.get(transaction_id=checkout_request_id)
         
        booking.payment_status = 'completed'
        booking.status = 'confirmed'
        booking.save()
        # Create a transaction record
        PaymentTransaction.objects.create(
            booking=booking,
            payment_method='mpesa',
            amount=booking.total_price,
            transaction_id=checkout_request_id,
            status='completed',
            payment_details=stk_callback
            )

    else:
        print(f"Payment failed with code {result_code}.")

    return HttpResponse("OK",status=200)

   
   
"""
def create_stripe_checkout_session(request, booking_id):
    # Create a Stripe Checkout Session and redirect user to payment page.
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'pending':
        try:
            stripe.api_key = settings.STRIPE_SECRET_KEY
            checkout_session = stripe.checkout.Session.create(
                ui_mode='embedded_page',
                return_url=request.build_absolute_uri(reverse('api:stripe_return', kwargs={'booking_id': booking_id})) + '?session_id={CHECKOUT_SESSION_ID}',
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'kes',
                        'product_data': {
                            'name': booking.tour.name,
                        },
                        'unit_amount': int(booking.total_price * 100), # Amount in cents
                    },
                    'quantity': booking.number_of_people,
                }],
                mode='payment',
                client_reference_id=booking_id,
            )
            # Save the session ID to track the payment
            booking.transaction_id = checkout_session.id
            booking.save()
            return render(request, 'main/payment_stripe.html', {
                'client_secret': checkout_session.client_secret,
                'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
                'booking': booking
            })
        except Exception as e:
            print("STRIPE ERROR:", str(e))
            return HttpResponse(f"<h3>Stripe Error</h3><p>{str(e)}</p>")
    return redirect('api:payment_method_select')

@login_required
def stripe_return(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    session_id = request.GET.get('session_id')
    
    if not session_id:
        messages.error(request, "Invalid payment return.")
        return redirect('api:payment_method_select')
        
    try:
        stripe.api_key = settings.STRIPE_SECRET_KEY
        session = stripe.checkout.Session.retrieve(session_id)
        
        if session.status == 'complete':
            return redirect('api:stripe_success', booking_id=booking_id)
        else:
            messages.warning(request, "Payment was not completed. You can try again.")
            return redirect('api:payment_method_select')
    except Exception as e:
        messages.error(request, f"Error verifying payment: {str(e)}")
        return redirect('api:payment_method_select')

def stripe_success(request, booking_id):
    # View for successful Stripe payment.
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    # Update booking status (webhook should also do this)
    if booking.payment_status != 'completed':
        booking.payment_status = 'completed'
        booking.status = 'confirmed'
        booking.save()
        PaymentTransaction.objects.create(
            booking=booking,
            payment_method=booking.payment_method,
            amount=booking.total_price,
            transaction_id=booking.transaction_id,
            status='completed'
        )
    messages.success(request, "Payment successful! Your booking is confirmed.")
    return redirect('booking_confirmation', booking_id=booking.id)

def stripe_cancel(request, booking_id):
    # View for cancelled Stripe payment.
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    messages.warning(request, "Payment was cancelled. You can try again.")
    return redirect('payment_method_select')

"""

@login_required
def payment_paystack(request, booking_id):
    """View to initialize and render the Paystack payment page."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('api:my_bookings')
        
   
    amount_in_cents = int(booking.total_price * 100)
    
    context = {
        'booking': booking,
        'amount_in_cents': amount_in_cents,
        'paystack_public_key': settings.PAYSTACK_PUBLIC_KEY,
        'user_email': request.user.email,
    }
    return render(request, 'main/payment_paystack.html', context)

@login_required
def verify_paystack_payment(request, booking_id):
    """Callback view to verify the transaction from Paystack servers."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    reference = request.GET.get('reference')
    
    if not reference:
        messages.error(request, "Invalid payment reference.")
        return redirect('api:payment_method_select')
        
    url = f"https://api.paystack.co/transaction/verify/{reference}"
    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"
    }
    
    try:
        response = requests.get(url, headers=headers)
        response_data = response.json()
        
        
        if response_data.get('status') == True and response_data.get('data', {}).get('status') == 'success':
            
            
            if booking.payment_status != 'completed':
                booking.payment_status = 'completed'
                booking.status = 'confirmed'
                booking.transaction_id = reference
                booking.save()
                
                PaymentTransaction.objects.create(
                    booking=booking,
                    payment_method='paystack',
                    amount=booking.total_price,
                    transaction_id=reference,
                    status='completed',
                    payment_details=response_data.get('data', {})
                )
            
            messages.success(request, "Paystack payment successful! Your booking is confirmed.")
            return redirect('api:booking_confirmation', booking_id=booking.id)
        else:
            # Payment failed or was not successful
            messages.error(request, "Payment could not be verified. Please try again.")
            return redirect('api:payment_method_select')
            
    except requests.exceptions.RequestException as e:
        messages.error(request, f"Error communicating with Paystack: {str(e)}")
        return redirect('api:payment_method_select')



def db_check(request):
    db_path = settings.DATABASES['default']['NAME']
    return HttpResponse(f"Database path: {db_path}")
  # adjust imports to your app



def tour_list(request):
    tours = Tour.objects.all()
    return render(request, 'main/tour_list.html', {'tours': tours})

def tour_detail(request, slug):
    tour = get_object_or_404(Tour, slug=slug)
    if request.method == 'POST':
        form = TourBookingForm(request.POST)
        if form.is_valid():
            request.session['booking_data'] = {
                'tour_id': tour.id,
                'booking_date': form.cleaned_data['booking_date'].isoformat(),
                'number_of_people': form.cleaned_data['number_of_people'],
                'special_requests': form.cleaned_data['special_requests'],
            }
            return redirect('main:payment_method_select')
    else:
        form = TourBookingForm(initial={'tour_id': tour.id})
    return render(request, 'main/tour_detail.html', {'tour': tour, 'form': form})

# New view for "Safari Tours in Kenya" (all tours)
def safari_tours(request):
    tours = Tour.objects.all()
    return render(request, 'main/safari_tours.html', {'tours': tours})

def national_parks(request):
    parks = NationalPark.objects.all()
    return render(request, 'main/national_parks.html', {'parks': parks})

def contact(request):
    if request.method == 'POST':
        # Email sending logic can be added here
        messages.success(request, "Thank you for your message. We'll get back to you soon!")
        return redirect('main:contact')
    return render(request, 'main/contact.html')

def about(request):
    return render(request, 'main/about.html')

# ---------- Payment views (same as before, keep them) ----------
@login_required
def payment_method_select(request):
    # ... same as earlier code ...
    pass

@login_required
def payment_credit_card(request, booking_id):
    # ... same as earlier ...
    pass

@login_required
def payment_mpesa(request, booking_id):
    # ... same as earlier ...
    pass

@login_required
def payment_paypal(request, booking_id):
    # ... same as earlier ...
    pass

@login_required
def payment_bank_transfer(request, booking_id):
    # ... same as earlier ...
    pass

@login_required
def booking_confirmation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'main/booking_confirmation.html', {'booking': booking})

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
    filter_by = request.GET.get('payment_method')
    if filter_by and filter_by != 'all':
        bookings = bookings.filter(payment_method=filter_by)
    return render(request, 'main/my_bookings.html', {'bookings': bookings, 'current_filter': filter_by or 'all'})





@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET  # Make sure this is defined in settings.py

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        return HttpResponse(status=400)

    # Handle the checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        booking_id = session.get('client_reference_id')
        try:
            booking = Booking.objects.get(id=booking_id)
            if booking.payment_status != 'completed':
                booking.payment_status = 'completed'
                booking.status = 'confirmed'
                booking.save()
                PaymentTransaction.objects.create(
                    booking=booking,
                    payment_method=booking.payment_method,
                    amount=booking.total_price,
                    transaction_id=session.id,
                    status='completed'
                )
        except Booking.DoesNotExist:
            print(f"Booking not found for ID: {booking_id}")
    return HttpResponse(status=200)




def tour_list(request):
    tours = Tour.objects.all()
    return render(request, 'main/tour_list.html', {'tours': tours})

def tour_detail(request, slug):
    tour = get_object_or_404(Tour, slug=slug)
    if request.method == 'POST':
        form = TourBookingForm(request.POST)
        if form.is_valid():
            request.session['booking_data'] = {
                'tour_id': tour.id,
                'booking_date': form.cleaned_data['booking_date'].isoformat(),
                'number_of_people': form.cleaned_data['number_of_people'],
                'special_requests': form.cleaned_data['special_requests'],
            }
            return redirect('api:payment_method_select')
    else:
        form = TourBookingForm(initial={'tour_id': tour.id})
    return render(request, 'main/tour_detail.html', {'tour': tour, 'form': form})

@login_required
def payment_method_select(request):
    if 'booking_data' not in request.session:
        messages.error(request, "Please start booking from a tour page.")
        return redirect('api:tour_list')
    
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST)
        if form.is_valid():
            payment_method = form.cleaned_data['payment_method']
            data = request.session['booking_data']
            tour = get_object_or_404(Tour, id=data['tour_id'])
            
            with transaction.atomic():
                booking = Booking.objects.create(
                    user=request.user,
                    tour=tour,
                    booking_date=data['booking_date'],
                    number_of_people=data['number_of_people'],
                    special_requests=data['special_requests'],
                    total_price=tour.price * data['number_of_people'],
                    payment_method=payment_method,
                    payment_status='pending',
                    status='pending'
                )
            booking_id = booking.id
            del request.session['booking_data']  # Clean up session
            
            # Redirect to the specific payment page WITH the booking_id
            if payment_method == 'credit_card':
                return redirect('api:payment_paystack', booking_id=booking_id)
            elif payment_method == 'mpesa':
                return redirect('api:payment_mpesa', booking_id=booking_id)
            elif payment_method == 'paypal':
                return redirect('api:payment_paypal', booking_id=booking_id)
            elif payment_method == 'bank_transfer':
                return redirect('api:payment_bank_transfer', booking_id=booking_id)
    else:
        form = PaymentMethodForm()
    return render(request, 'main/payment_method_select.html', {'form': form})


@login_required
def payment_mpesa(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('api:my_bookings')
    
    if request.method == 'POST':
        form = MpesaPaymentForm(request.POST)
        if form.is_valid():
            phone_number = form.cleaned_data['phone_number']
            
            # format the number correctly
            if not phone_number.startswith('254'):
                phone_number = '254' + phone_number.lstrip('0')
                
            amount = int(booking.total_price)
            account_reference = f"BOOK{booking.id}"
            transaction_desc = f"Payment for {booking.tour.name}"

            # The url to your callback view
            callback_url = request.build_absolute_uri(reverse('api:mpesa_callback'))

            try:
                cl = MpesaClient()
                response = cl.stk_push(phone_number, amount, account_reference, transaction_desc, callback_url)
                print("Safaricom API Response:", response.json() if hasattr(response, 'json') else response)

                # Extract the tracking ID from the response and save it
                try:
                    response_data = response if isinstance(response, dict) else response.json()
                    if 'CheckoutRequestID' in response_data:
                        booking.transaction_id = response_data['CheckoutRequestID']
                        booking.save()
                except Exception as parse_e:
                    print(f"Warning: Could not save CheckoutRequestID: {str(parse_e)}")

                messages.info(request, "STK Push sent. Please check your phone and enter your PIN to complete payment.")
                return redirect('api:payment_status', booking_id=booking.id)
            except Exception as e:
                messages.error(request, f"Failed to connect to M-pesa: {str(e)}")
    else:
        form = MpesaPaymentForm()

    return render(request, 'main/payment_mpesa.html', {'booking': booking, 'form': form})



def get_paypal_access_token():
    """
    Helper function to authenticate with PayPAl.
    """
    url ="https://api-m.sandbox.paypal.com/v1/oauth2/token" # use live url for production
    headers = {
        "Accept": "application/json",
        "Accept-Language": "en_us"
               }
    data = {"grant_type":"client_credentials"}

    response = requests.post(
        url,
        auth=(settings.PAYPAL_CLIENT_ID,
              settings.PAYPAL_SECRET_KEY),
              headers=headers,
              data=data
    )
    if response.status_code == 200:
        return response.json().get('access_token')
    return None


@login_required
def payment_paypal(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect("api:my_bookings")
    
    if request.method == 'POST':
        paypal_order_id = request.POST.get('order_id')

        if not paypal_order_id:
            messages.error(request, "invalid Payment details")
            return redirect('api:payment_paypal', booking_id=booking_id)
        
        access_token = get_paypal_access_token()
        if not access_token:
            messages.error(request, "Payment gateway configuration error.")
            return redirect("api:payment_paypal", booking_id=booking_id)
        
        # Capture the payment officially via paypal API
        capture_url = f"https://api-m.sandbox.paypal.com/v2/checkout/orders/{paypal_order_id}/capture"
        headers = {
            "Content-Type":"application/json",
            "Authorization": f"Bearer {access_token}"
        }

        response = requests.post(capture_url, headers=headers)
        capture_data = response.json()

        if response.status_code == 201 and capture_data.get('status') == 'COMPLETED':
            # extract the actual transaction id from Paypal
            try:
                actual_txn_id = capture_data['purchase_units'][0]['payments']['captures'][0]['id']
                payer_email = capture_data['payer']['email_address']
            except (KeyError, IndexError):
                actual_txn_id = paypal_order_id
                payer_email = "unknown@paypal.com"

            # update the database
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.transaction_id = actual_txn_id
            booking.save()
        
            PaymentTransaction.objects.create(
                booking=booking,
                payment_method='paypal',
                amount=booking.total_price,
                transaction_id=actual_txn_id,
                payment_details={
                    'email': payer_email,
                    'paypal_order_id': paypal_order_id
                }
            )

            messages.success(request, "PayPal payment successful! Your booking is confirmed.")
            return redirect('api:booking_confirmation', booking_id=booking_id)

        else:   
            messages.error(request, "Payment could not be captured. Please try again.")
            return redirect('api:payment_paypal', booking_id=booking_id)
    else:
        # GET request: render the page with the paypal JS buttons
        context = { 
            'booking' : booking,
            'paypal_client_id': settings.PAYPAL_CLIENT_ID
        }
        return render(request, 'main/payment_paypal.html', context)

@login_required
def payment_bank_transfer(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('main:my_bookings')
    
    bank_details = {
        'bank_name': 'African Unity Bank',
        'account_name': 'African Jungle Explorer Ltd',
        'account_number': '1023456789',
        'swift_code': 'AUNIKENA',
    }
    if request.method == 'POST':
        form = BankTransferForm(request.POST)
        if form.is_valid():
            txn_id = f"BT_{uuid.uuid4().hex[:10].upper()}"
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.transaction_id = txn_id
            booking.save()
            PaymentTransaction.objects.create(
                booking=booking,
                payment_method='bank_transfer',
                amount=booking.total_price,
                transaction_id=txn_id,
                payment_details={'account_name': form.cleaned_data['account_name']}
            )
            messages.success(request, "Bank transfer recorded. Your booking is confirmed.")
            return redirect('main:booking_confirmation', booking_id=booking.id)
    else:
        form = BankTransferForm()
    return render(request, 'main/payment_bank_transfer.html', {'booking': booking, 'form': form, 'bank_details': bank_details})

@login_required
def booking_confirmation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'main/booking_confirmation.html', {'booking': booking})

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
    filter_by = request.GET.get('payment_method')
    if filter_by and filter_by != 'all':
        bookings = bookings.filter(payment_method=filter_by)
    return render(request, 'main/my_bookings.html', {'bookings': bookings, 'current_filter': filter_by or 'all'})

def about(request):
    return render(request, 'main/about.html')


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            message = form.cleaned_data['message']

            # Send email to site admin / company
            subject = f"New contact message from {name}"
            body = f"Name: {name}\nEmail: {email}\n\nMessage:\n{message}"
            recipient_list = [settings.CONTACT_EMAIL]  # set in settings.py

            try:
                send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipient_list)
                messages.success(request, "Your message has been sent. We'll get back to you soon.")
                return redirect('contact')  # or redirect to same page
            except Exception as e:
                messages.error(request, "Sorry, something went wrong. Please try again later.")
                # Optionally log the error
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ContactForm()

    return render(request, 'main/contact.html', {'form': form})

