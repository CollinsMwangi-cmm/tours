from django.shortcuts import render
from .models import *
# main/views.py
import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Tour, Booking, PaymentTransaction
from .forms import (
    TourBookingForm, PaymentMethodForm, CreditCardPaymentForm,
    MpesaPaymentForm, PayPalPaymentForm, BankTransferForm
)
# main/views.py (corrected stripe_webhook function)
import stripe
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
from .forms import TourBookingForm, PaymentMethodForm, CreditCardPaymentForm, MpesaPaymentForm, PayPalPaymentForm, BankTransferForm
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
from .utils import MpesaClient
from .models import Booking, PaymentTransaction  # Adjust import

mpesa_client = MpesaClient()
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
def initiate_mpesa_payment(request, booking_id):
    """View to handle the M-Pesa payment form and initiate STK push."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        phone_number = request.POST.get('phone_number')
        # Ensure phone number is in the correct format (e.g., 2547XXXXXXXX)
        if not phone_number.startswith('254'):
            phone_number = '254' + phone_number.lstrip('0')
        account_ref = f"BOOK{booking.id}"
        response = mpesa_client.stk_push(
            phone_number=phone_number,
            amount=str(booking.total_price),
            account_reference=account_ref,
            transaction_desc=f"Payment for {booking.tour.name}"
        )
        if response.get('ResponseCode') == '0':
            # Save the CheckoutRequestID to track this transaction
            booking.transaction_id = response.get('CheckoutRequestID')
            booking.save()
            messages.info(request, "STK Push sent. Please check your phone and enter your PIN to complete payment.")
            return redirect('payment_status', booking_id=booking.id)
        else:
            messages.error(request, f"STK Push failed: {response.get('errorMessage')}")
    return render(request, 'payments/mpesa_payment.html', {'booking': booking})

@login_required
def payment_status(request, booking_id):
    """View to show the status of a payment."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'payments/payment_status.html', {'booking': booking})

@csrf_exempt
def mpesa_callback(request):
    """Callback URL for Safaricom to send payment confirmation."""
    data = json.loads(request.body)
    print("M-Pesa Callback Received:", data)
    # Extract transaction details
    stk_callback = data.get('Body', {}).get('stkCallback', {})
    result_code = stk_callback.get('ResultCode')
    checkout_request_id = stk_callback.get('CheckoutRequestID')
    try:
        booking = Booking.objects.get(transaction_id=checkout_request_id)
        if result_code == 0: # Payment successful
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
            # Payment failed
            booking.payment_status = 'failed'
            booking.save()
    except Booking.DoesNotExist:
        print(f"Booking not found for CheckoutRequestID: {checkout_request_id}")
    return HttpResponse(status=200)





def create_stripe_checkout_session(request, booking_id):
    """Create a Stripe Checkout Session and redirect user to payment page."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'pending':
        try:
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': booking.tour.name,
                        },
                        'unit_amount': int(booking.total_price * 100), # Amount in cents
                    },
                    'quantity': booking.number_of_people,
                }],
                mode='payment',
                success_url=request.build_absolute_uri(f'/payments/stripe/success/{booking_id}/'),
                cancel_url=request.build_absolute_uri(f'/payments/stripe/cancel/{booking_id}/'),
                client_reference_id=booking_id,
            )
            # Save the session ID to track the payment
            booking.transaction_id = checkout_session.id
            booking.save()
            return redirect(checkout_session.url, code=303)
        except Exception as e:
            messages.error(request, f"Could not create Stripe session: {str(e)}")
            return redirect('payment_method_select')
    return redirect('payment_method_select')

def stripe_success(request, booking_id):
    """View for successful Stripe payment."""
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
    """View for cancelled Stripe payment."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    messages.warning(request, "Payment was cancelled. You can try again.")
    return redirect('payment_method_select')




@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']
    endpoint_secret = os.getenv('STRIPE_WEBHOOK_SECRET') # Add this to your .env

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
            return redirect('main:payment_method_select')
    else:
        form = TourBookingForm(initial={'tour_id': tour.id})
    return render(request, 'main/tour_detail.html', {'tour': tour, 'form': form})

@login_required
def payment_method_select(request):
    if 'booking_data' not in request.session:
        messages.error(request, "Please start booking from a tour page.")
        return redirect('main:tour_list')
    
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
                return redirect('main:payment_credit_card', booking_id=booking_id)
            elif payment_method == 'mpesa':
                return redirect('main:payment_mpesa', booking_id=booking_id)
            elif payment_method == 'paypal':
                return redirect('main:payment_paypal', booking_id=booking_id)
            elif payment_method == 'bank_transfer':
                return redirect('main:payment_bank_transfer', booking_id=booking_id)
    else:
        form = PaymentMethodForm()
    return render(request, 'main/payment_method_select.html', {'form': form})

@login_required
def payment_credit_card(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('main:my_bookings')
    
    if request.method == 'POST':
        form = CreditCardPaymentForm(request.POST)
        if form.is_valid():
            txn_id = f"CC_{uuid.uuid4().hex[:12].upper()}"
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.transaction_id = txn_id
            booking.save()
            PaymentTransaction.objects.create(
                booking=booking,
                payment_method='credit_card',
                amount=booking.total_price,
                transaction_id=txn_id,
                payment_details={'card_last4': form.cleaned_data['card_number'][-4:]}
            )
            messages.success(request, "Payment successful! Your booking is confirmed.")
            return redirect('main:booking_confirmation', booking_id=booking.id)
    else:
        form = CreditCardPaymentForm()
    return render(request, 'main/payment_credit_card.html', {'booking': booking, 'form': form})

@login_required
def payment_mpesa(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('main:my_bookings')
    
    if request.method == 'POST':
        form = MpesaPaymentForm(request.POST)
        if form.is_valid():
            txn_id = f"MPESA_{uuid.uuid4().hex[:8].upper()}"
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.transaction_id = txn_id
            booking.save()
            PaymentTransaction.objects.create(
                booking=booking,
                payment_method='mpesa',
                amount=booking.total_price,
                transaction_id=txn_id,
                payment_details={'phone': form.cleaned_data['phone_number']}
            )
            messages.success(request, "M-Pesa payment successful! Your booking is confirmed.")
            return redirect('main:booking_confirmation', booking_id=booking.id)
    else:
        form = MpesaPaymentForm()
    return render(request, 'main/payment_mpesa.html', {'booking': booking, 'form': form})

@login_required
def payment_paypal(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.payment_status == 'completed':
        messages.warning(request, "This booking has already been paid.")
        return redirect('main:my_bookings')
    
    if request.method == 'POST':
        form = PayPalPaymentForm(request.POST)
        if form.is_valid():
            txn_id = f"PYPL_{uuid.uuid4().hex[:10].upper()}"
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.transaction_id = txn_id
            booking.save()
            PaymentTransaction.objects.create(
                booking=booking,
                payment_method='paypal',
                amount=booking.total_price,
                transaction_id=txn_id,
                payment_details={'email': form.cleaned_data['email']}
            )
            messages.success(request, "PayPal payment successful! Your booking is confirmed.")
            return redirect('main:booking_confirmation', booking_id=booking.id)
    else:
        form = PayPalPaymentForm()
    return render(request, 'main/payment_paypal.html', {'booking': booking, 'form': form})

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

