from django.db import models


from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

# Existing Tour model (keep as is)
class Tour(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    short_description = models.CharField(max_length=300)
    duration = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    max_people = models.IntegerField(default=10)
    image = models.ImageField(upload_to='media/', null=True, blank=True)
    featured = models.BooleanField(default=False)
    includes = models.TextField(blank=True)
    excludes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # New fields for "Popular Day Trips" vs "Multi-Day Safaris"
    is_popular_day_trip = models.BooleanField(default=False)
    is_multi_day_safari = models.BooleanField(default=False)

    def __str__(self): return self.name
    def get_includes_list(self): return [i.strip() for i in self.includes.split(',')] if self.includes else []
    def get_excludes_list(self): return [i.strip() for i in self.excludes.split(',')] if self.excludes else []


class SliderImage(models.Model):
    title = models.CharField(max_length=200, blank=True)
    subtitle = models.CharField(max_length=300, blank=True, help_text="Short description")
    image = models.ImageField(upload_to='media/')   # ✅ no 'media/' here

    def __str__(self):
        return self.title or f"Slider {self.id}"





# Blog Post for "Travel Insights & Tips"
class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    excerpt = models.TextField()
    content = models.TextField()
    image = models.ImageField(upload_to='blog/')
    created_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.title

# National Park
class NationalPark(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    image = models.ImageField(upload_to='parks/')
    location = models.CharField(max_length=200)
    best_time = models.CharField(max_length=200)
    attractions = models.TextField(help_text="Comma separated")

    def __str__(self):
        return self.name

    def get_attractions_list(self):
        return [a.strip() for a in self.attractions.split(',')] if self.attractions else []

# Booking model (existing, but add transaction_id field if missing)
class Booking(models.Model):
    PAYMENT_METHODS = [
        ('credit_card', 'Credit/Debit Card'),
        ('mpesa', 'M-Pesa'),
        ('paypal', 'PayPal'),
        ('bank_transfer', 'Bank Transfer'),
    ]
    STATUS = [
        ('pending', 'Pending'), 
        ('confirmed', 'Confirmed'), 
        ('cancelled', 'Cancelled'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name='bookings')
    booking_date = models.DateField(default=timezone.now)
    number_of_people = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(20)])
    special_requests = models.TextField(blank=True)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_status = models.CharField(max_length=20, default='pending')
    transaction_id = models.CharField(max_length=200, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.total_price:
            self.total_price = self.tour.price * self.number_of_people
        super().save(*args, **kwargs)

class PaymentTransaction(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='transactions')
    payment_method = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_id = models.CharField(max_length=200, unique=True)
    status = models.CharField(max_length=20, default='completed')
    payment_details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)




class ContactSubmission(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField()
    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} <{self.email}>"



