from django.contrib import admin
from .models import *




@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at")
    search_fields = ("name", "email", "message")
    ordering = ("-created_at",)


# National Park Admin
@admin.register(NationalPark)
class NationalParkAdmin(admin.ModelAdmin):
    list_display = ['name', 'location', 'best_time']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'location', 'description']
    list_filter = ['location', 'best_time']
    fields = ['name', 'slug', 'description', 'image', 'location', 'best_time', 'attractions']



@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ['name', 'duration', 'price', 'featured']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'description']
    list_filter = ['featured', 'duration']

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['user', 'tour', 'booking_date', 'number_of_people', 'total_price', 'payment_method', 'payment_status', 'status']
    list_filter = ['payment_method', 'payment_status', 'status', 'booking_date']
    search_fields = ['user__username', 'tour__name', 'transaction_id']
    readonly_fields = ['created_at']  # removed 'updated_at' since it doesn't exist

@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ['booking', 'payment_method', 'amount', 'transaction_id', 'status', 'created_at']
    list_filter = ['payment_method', 'status']
    search_fields = ['transaction_id', 'booking__user__username']



@admin.register(SliderImage)
class SliderImageAdmin(admin.ModelAdmin):
    list_display = ['title', 'subtitle', 'image_preview']   # optional image preview
    search_fields = ['title', 'subtitle']
    fieldsets = (
        (None, {
            'fields': ('title', 'subtitle', 'image')
        }),
    )

    # Optional: show a thumbnail in the list view
    def image_preview(self, obj):
        if obj.image:
            from django.utils.html import format_html
            return format_html('<img src="{}" width="50" height="50" style="object-fit:cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'