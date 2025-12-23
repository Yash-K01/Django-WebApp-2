from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from .models import Bus, Route, Schedule, Booking, Announcement, Profile
from .forms import UserRegisterForm, UserProfileForm
from django.utils import timezone
from datetime import datetime, timedelta
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
import json
import razorpay
from django.db import models
from django.template.loader import get_template
from xhtml2pdf import pisa
from io import BytesIO
import os
from django.conf import settings

def home(request):
    announcements = Announcement.objects.filter(is_active=True).order_by('-created_at')[:5]
    return render(request, 'ticket/home.html', {'announcements': announcements})

def about(request):
    return render(request, 'ticket/about.html')

def contact(request):
    return render(request, 'ticket/contact.html')

def privacy_policy(request):
    return render(request, 'ticket/privacy_policy.html')

def terms_conditions(request):
    return render(request, 'ticket/terms_conditions.html')

@login_required
def routes(request):
    # Initialize data if empty
    if Route.objects.count() == 0:
        from .models import initialize_maharashtra_data
        initialize_maharashtra_data()
    
    if request.method == 'POST':
        bus_type = request.POST.get('bus_type')
        source = request.POST.get('source')
        destination = request.POST.get('destination')
        journey_date = request.POST.get('date')
        passengers = int(request.POST.get('passengers', 1))
        
        # Get schedules for selected route and bus type
        schedules = Schedule.objects.filter(
            route__source=source,
            route__destination=destination,
            bus__bus_type=bus_type,
            is_active=True
        ).select_related('bus', 'route')
        
        # Prepare schedule data with calculated amounts
        schedules_with_totals = []
        for schedule in schedules:
            total = schedule.route.distance * schedule.price_per_km * passengers
            schedules_with_totals.append({
                'schedule': schedule,
                'total_amount': total,
                'stops': schedule.route.get_stops(bus_type)
            })
        
        return render(request, 'ticket/routes.html', {
            'bus_type': bus_type,
            'schedules': schedules_with_totals,
            'passengers': passengers,
            'source': source,
            'destination': destination,
            'journey_date': journey_date
        })
    
    # Get unique sources and destinations for dropdowns
    sources = Route.objects.values_list('source', flat=True).distinct()
    # destinations = Route.objects.values_list('destination', flat=True).distinct()
    
    return render(request, 'ticket/routes.html', {
        'sources': sources,
        # 'destinations': destinations
    })

def get_destinations(request):
    source = request.GET.get('source')
    destinations = Route.objects.filter(source=source).values_list('destination', flat=True).distinct()
    return JsonResponse(list(destinations), safe=False)

def get_routes(request):
    source = request.GET.get('source')
    destination = request.GET.get('destination')
    routes = Route.objects.filter(source=source, destination=destination)
    data = [{
        'id': route.id,
        'distance': route.distance,
        'taluka_stops': route.taluka_stops,
        'all_stops': route.all_stops
    } for route in routes]
    return JsonResponse(data, safe=False)

@login_required
def seat_selection(request, schedule_id):
    schedule = get_object_or_404(Schedule, id=schedule_id)
    passengers = int(request.GET.get('passengers', 1))
    source = request.GET.get('source')
    destination = request.GET.get('destination')
    journey_date = request.GET.get('journey_date')
    
    # Calculate distance and price (simplified)
    distance = schedule.route.distance
    total_amount = distance * schedule.price_per_km * passengers
    
    if request.method == 'POST':
        selected_seats = request.POST.getlist('seats')
        
        if len(selected_seats) != passengers:
            messages.error(request, 'Please select exactly the number of seats matching your passengers.')
            return redirect('seat_selection', schedule_id=schedule_id)
        
        # Create booking
        booking = Booking.objects.create(
            user=request.user,
            schedule=schedule,
            journey_date=journey_date,
            source=source,
            destination=destination,
            distance=distance,
            total_amount=total_amount,
            seats=",".join(selected_seats),
            status='confirmed'
        )
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(f"Booking ID: {booking.id}\nUser: {request.user.username}\nBus: {schedule.bus.bus_number}")
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer)
        filename = f'qr_{booking.id}.png'
        booking.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)
        booking.save()
        
        return redirect('payment', booking_id=booking.id)
    
    # Generate seat layout (simplified)
    seats = [f"{i}{j}" for i in range(1, 11) for j in ['A', 'B', 'C', 'D']]
    booked_seats = Booking.objects.filter(
        schedule=schedule,
        journey_date=journey_date,
        status='confirmed'
    ).values_list('seats', flat=True)
    
    booked_seats_list = []
    for seats_str in booked_seats:
        booked_seats_list.extend(seats_str.split(','))
    
    return render(request, 'ticket/seat_selection.html', {
        'schedule': schedule,
        'passengers': passengers,
        'source': source,
        'destination': destination,
        'journey_date': journey_date,
        'total_amount': total_amount,
        'seats': seats,
        'booked_seats': booked_seats_list
    })

@login_required
def payment(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if request.method == 'POST':
        # Verify payment (in production, you should verify the signature)
        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        
        # Process payment
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        payment = client.payment.fetch(razorpay_payment_id)
        
        if payment['status'] == 'captured':
            booking.status = 'confirmed'
            booking.payment_id = razorpay_payment_id
            booking.save()
            messages.success(request, 'Payment successful! Your ticket has been booked.')
            return redirect('ticket_view', booking_id=booking.id)
        else:
            messages.error(request, 'Payment failed. Please try again.')
            return redirect('payment', booking_id=booking.id)
    
    # Create order for Razorpay
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    amount = int(booking.total_amount * 100)  # Razorpay expects amount in paise
    
    data = {
        "amount": amount,
        "currency": "INR",
        "receipt": f"booking_{booking.id}",
        "notes": {
            "booking_id": booking.id,
            "user": request.user.username
        }
    }
    order = client.order.create(data=data)
    
    return render(request, 'ticket/payment.html', {
        'booking': booking,
        'razorpay_order_id': order['id'],
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'amount': amount
    })

@login_required
def ticket_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    # Handle PDF download request
    if request.GET.get('download') == 'pdf':
        return generate_ticket_pdf(request, booking)
    
    return render(request, 'ticket/ticket.html', {'booking': booking})

def generate_ticket_pdf(request, booking):
    # Get absolute path to QR code for PDF generation
    qr_code_path = os.path.join(settings.MEDIA_ROOT, booking.qr_code.name)
    
    context = {
        'booking': booking,
        'qr_code_path': qr_code_path,
        'static_path': os.path.join(settings.BASE_DIR, 'static')
    }
    
    template = get_template('ticket/ticket_pdf.html')
    html = template.render(context)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="SakshiTravels_Ticket_{booking.id}.pdf"'
    
    # Generate PDF
    pisa_status = pisa.CreatePDF(
        html,
        dest=response,
        link_callback=link_callback
    )
    
    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)
    return response

def link_callback(uri, rel):
    """
    Convert HTML URIs to absolute system paths so xhtml2pdf can access those resources
    """
    # Handle static files
    if uri.startswith('static/'):
        path = os.path.join(settings.BASE_DIR, uri[1:])
    # Handle media files
    elif uri.startswith('media/'):
        path = os.path.join(settings.MEDIA_ROOT, uri[6:])
    else:
        return uri
    
    # Make sure the file exists
    if not os.path.isfile(path):
        raise Exception(f'Media URI not found: {path}')
    
    return path

@login_required
def my_tickets(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-booking_date')
    return render(request, 'ticket/ticket_list.html', {'bookings': bookings})

@login_required
def cancel_ticket(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if request.method == 'POST':
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, 'Your ticket has been cancelled. Refund will be processed shortly.')
        return redirect('my_tickets')
    
    return render(request, 'ticket/cancel_confirm.html', {'booking': booking})

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.create(user=user)
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! Please complete your profile.')
            login(request, user)
            return redirect('profile')
    else:
        form = UserRegisterForm()
    return render(request, 'ticket/register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            # Redirect to 'next' parameter if it exists, otherwise to LOGIN_REDIRECT_URL
            next_url = request.GET.get('next', None)
            if next_url:
                return redirect(next_url)
            return redirect(settings.LOGIN_REDIRECT_URL)
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'ticket/login.html')

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect(settings.LOGOUT_REDIRECT_URL)

@login_required
def profile(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = Profile.objects.create(user=request.user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'ticket/profile.html', {'form': form})

def get_cities(request):
    term = request.GET.get('term', '')
    cities = Route.objects.filter(
        models.Q(source__icontains=term) | models.Q(destination__icontains=term)
    ).values_list('source', 'destination').distinct()
    
    # Flatten and deduplicate
    city_list = set()
    for source, dest in cities:
        city_list.add(source)
        city_list.add(dest)
    
    return JsonResponse(sorted(list(city_list)), safe=False)

@csrf_exempt
def razorpay_webhook(request):
    if request.method == 'POST':
        payload = request.body
        sig_header = request.META['HTTP_X_RAZORPAY_SIGNATURE']
        
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        
        try:
            client.utility.verify_webhook_signature(
                payload,
                sig_header,
                settings.RAZORPAY_WEBHOOK_SECRET
            )
            # Process verified webhook
            return HttpResponse(status=200)
        except:
            return HttpResponse(status=400)
    
    return HttpResponse(status=405)
