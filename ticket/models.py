from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from datetime import datetime, timedelta
import random
import string

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    mobile_no = models.CharField(max_length=15)
    address = models.TextField()
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return f'{self.user.username} Profile'

class Bus(models.Model):
    BUS_TYPES = (
        ('AC', 'AC'),
        ('Non-AC', 'Non-AC'),
        ('Local', 'Local')
    )
    bus_number = models.CharField(max_length=20, unique=True)
    bus_name = models.CharField(max_length=100)
    bus_type = models.CharField(max_length=10, choices=BUS_TYPES)
    capacity = models.PositiveIntegerField(default=50)
    features = models.TextField()  # Changed from facilities to features
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.bus_number} - {self.bus_name} ({self.bus_type})"

    def save(self, *args, **kwargs):
        if not self.pk:  # Only on creation
            if not self.bus_number:
                # Generate MH15-XX1234 format number
                letters = ''.join(random.choices(string.ascii_uppercase, k=2))
                digits = ''.join(random.choices(string.digits, k=4))
                self.bus_number = f"MH15-{letters}{digits}"
            
            # Set features based on bus type
            if self.bus_type == 'AC':
                self.features = "AC, Charging Points, WiFi, Water Bottle"
            elif self.bus_type == 'Non-AC':
                self.features = "Charging Points, Water Bottle"
            else:
                self.features = "Basic Seating"
        
        super().save(*args, **kwargs)

class Route(models.Model):
    source = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    distance = models.FloatField(help_text="Distance in km")
    taluka_stops = models.TextField(blank=True)
    all_stops = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('source', 'destination')

    def __str__(self):
        return f"{self.source} to {self.destination}"

    def get_stops(self, bus_type):
        if bus_type == 'AC':
            return []
        elif bus_type == 'Non-AC':
            return [s.strip() for s in self.taluka_stops.split(',') if s.strip()]
        else:
            return [s.strip() for s in self.all_stops.split(',') if s.strip()]

class Schedule(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE)
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE)
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    price_per_km = models.FloatField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['departure_time']

    def __str__(self):
        return f"{self.bus.bus_number} - {self.route} at {self.departure_time.strftime('%H:%M')}"

    def save(self, *args, **kwargs):
        # Calculate arrival time based on bus type and distance
        base_speed = 50  # km/h base speed
        
        if self.bus.bus_type == 'AC':
            speed_factor = 1.2  # AC buses are faster
        elif self.bus.bus_type == 'Non-AC':
            speed_factor = 1.0  # Normal speed
        else:
            speed_factor = 0.8  # Local buses are slower
            
        travel_hours = self.route.distance / (base_speed * speed_factor)
        
        # Convert departure_time to datetime for calculation
        departure_dt = datetime.combine(datetime.today(), self.departure_time)
        arrival_dt = departure_dt + timedelta(hours=travel_hours)
        self.arrival_time = arrival_dt.time()
        
        # Set price per km based on bus type
        if self.bus.bus_type == 'AC':
            self.price_per_km = 2.5
        elif self.bus.bus_type == 'Non-AC':
            self.price_per_km = 1.8
        else:
            self.price_per_km = 1.2
            
        super().save(*args, **kwargs)

class Booking(models.Model):
    STATUS_CHOICES = (
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed')
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE)
    journey_date = models.DateField()
    seats = models.CharField(max_length=100)
    total_amount = models.FloatField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    booking_date = models.DateTimeField(auto_now_add=True)
    qr_code = models.ImageField(upload_to='qr_codes/', blank=True, null=True)

    def __str__(self):
        return f"Booking #{self.id} - {self.user.username}"

class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

def initialize_maharashtra_data():
    """Initialize Maharashtra routes, buses and schedules"""
    if Route.objects.count() > 0:
        return  # Already initialized
    
    # 20 Popular Maharashtra Routes with stops
    routes_data = [
        # Format: (source, destination, distance, taluka_stops, all_stops)
        ('Mumbai', 'Pune', 150, 'Khopoli, Lonavala', 
         'Thane, Kalyan, Khopoli, Lonavala, Talegaon, Chinchwad'),
        ('Pune', 'Nashik', 210, 'Shikrapur, Sangamner', 
         'Chakan, Shikrapur, Narayangaon, Sangamner, Sinnar'),
        ('Mumbai', 'Nashik', 180, 'Kalyan, Igatpuri', 
         'Thane, Kalyan, Kasara, Igatpuri, Ozar'),
        ('Pune', 'Kolhapur', 240, 'Satara, Karad', 
         'Khadakwasla, Wai, Satara, Karad, Hatkanangale'),
        ('Mumbai', 'Goa', 600, 'Panvel, Kolad, Chiplun', 
         'Panvel, Pen, Kolad, Mangaon, Chiplun, Kankavli, Kudal'),
        ('Pune', 'Aurangabad', 260, 'Ahmednagar, Vaijapur', 
         'Shikrapur, Ahmednagar, Rahuri, Vaijapur'),
        ('Nashik', 'Aurangabad', 180, 'Sinnar, Yeola', 
         'Sinnar, Niphad, Yeola, Gangapur'),
        ('Mumbai', 'Nagpur', 850, 'Nashik, Dhule, Jalgaon', 
         'Thane, Nashik, Dhule, Jalgaon, Akola, Amravati'),
        ('Pune', 'Shirdi', 200, 'Shikrapur, Rahata', 
         'Chakan, Shikrapur, Rahata, Kopargaon'),
        ('Mumbai', 'Shirdi', 250, 'Nashik, Sinnar', 
         'Thane, Nashik, Sinnar, Rahata'),
        ('Pune', 'Mahabaleshwar', 120, 'Wai, Panchgani', 
         'Khadakwasla, Wai, Panchgani'),
        ('Mumbai', 'Mahabaleshwar', 270, 'Panvel, Lonavala, Pune', 
         'Panvel, Lonavala, Pune, Wai'),
        ('Pune', 'Alibaug', 150, 'Khopoli, Pen', 
         'Chakan, Khopoli, Pen, Roha'),
        ('Mumbai', 'Alibaug', 100, 'Panvel', 
         'Chembur, Panvel, Khopoli, Pen'),
        ('Nashik', 'Shirdi', 90, 'Sinnar, Rahata', 
         'Sinnar, Rahata, Kopargaon'),
        ('Pune', 'Ratnagiri', 300, 'Satara, Patan', 
         'Satara, Karad, Patan, Chiplun'),
        ('Mumbai', 'Ratnagiri', 330, 'Panvel, Mahad', 
         'Panvel, Pen, Mahad, Chiplun'),
        ('Pune', 'Solapur', 250, 'Indapur, Mohol', 
         'Indapur, Barshi, Mohol'),
        ('Mumbai', 'Solapur', 400, 'Pune, Indapur', 
         'Pune, Indapur, Barshi'),
        ('Nagpur', 'Pune', 800, 'Amravati, Ahmednagar', 
         'Amravati, Akola, Ahmednagar, Shikrapur')
    ]

    # Create routes
    for source, dest, dist, taluka, all_stops in routes_data:
        Route.objects.create(
            source=source,
            destination=dest,
            distance=dist,
            taluka_stops=taluka,
            all_stops=all_stops
        )

    # Create 20 buses (7 AC, 8 Non-AC, 5 Local)
    bus_types = ['AC']*7 + ['Non-AC']*8 + ['Local']*5
    for i, bus_type in enumerate(bus_types):
        bus_name = f"{bus_type} Bus {i+1}"
        Bus.objects.create(
            bus_name=bus_name,
            bus_type=bus_type,
            capacity=50
        )

    # Create schedules for each route and bus type (4 per day)
    for route in Route.objects.all():
        for bus in Bus.objects.filter(bus_type='AC'):
            if route.source == 'Mumbai' and route.destination == 'Pune':
                # Example: Create 4 AC buses daily for Mumbai-Pune
                for hour in [6, 10, 15, 21]:  # 6AM, 10AM, 3PM, 9PM
                    Schedule.objects.create(
                        route=route,
                        bus=bus,
                        departure_time=f"{hour}:00",
                        price_per_km=2.5
                    )
        
        # Similar for Non-AC and Local buses
        # This is simplified - in practice you'd create a proper scheduling algorithm
        for bus in Bus.objects.filter(bus_type='Non-AC'):
            if route.source == 'Mumbai' and route.destination == 'Pune':
                for hour in [5, 9, 14, 20]:
                    Schedule.objects.create(
                        route=route,
                        bus=bus,
                        departure_time=f"{hour}:00",
                        price_per_km=1.8
                    )
        
        for bus in Bus.objects.filter(bus_type='Local'):
            if route.source == 'Mumbai' and route.destination == 'Pune':
                for hour in [4, 8, 13, 19]:
                    Schedule.objects.create(
                        route=route,
                        bus=bus,
                        departure_time=f"{hour}:00",
                        price_per_km=1.2
                    )

    # Create some announcements
    Announcement.objects.create(
        title="New AC Buses Added on Mumbai-Pune Route",
        content="We have added 4 new AC buses daily on Mumbai-Pune route for your comfort."
    )
    Announcement.objects.create(
        title="Special Discount for Local Buses",
        content="Get 10% discount on all local bus bookings made this week."
    )
