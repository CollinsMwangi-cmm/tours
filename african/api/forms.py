from django import forms
from .models import Booking
import re

from django import forms
from .models import ContactSubmission
from django.core.validators import EmailValidator

class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'required': True}),
        label="Name"
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'required': True}),
        label="Email",
        validators=[EmailValidator()]
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 5, 'class': 'form-control', 'required': True}),
        label="Message"
    )



class TourBookingForm(forms.Form):
    tour_id = forms.IntegerField(widget=forms.HiddenInput())
    booking_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    number_of_people = forms.IntegerField(min_value=1, max_value=20, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    special_requests = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}))

class PaymentMethodForm(forms.Form):
    payment_method = forms.ChoiceField(
        choices=Booking.PAYMENT_METHODS,
        widget=forms.RadioSelect(attrs={'class': 'payment-method-radio'})
    )



class MpesaPaymentForm(forms.Form):
    phone_number = forms.CharField(widget=forms.TextInput(attrs={'placeholder': '254712345678', 'class': 'form-control'}))

class PayPalPaymentForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'paypal@example.com', 'class': 'form-control'}))

class BankTransferForm(forms.Form):
    account_name = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    reference_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))