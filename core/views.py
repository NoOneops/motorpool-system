from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Sum
from django.shortcuts import get_object_or_404, redirect, render, resolve_url
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import localdate
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from django.contrib.auth import views as auth_views

from borrowing.models import BorrowingRequest
from driver_logs.models import DriverLog
from inventory.models import InventoryItem
from maintenance.models import MaintenanceRecord
from vehicles.models import Vehicle
from .forms import StaffRegistrationForm

def homepage(request):
    """Homepage - shows available vehicles"""
    available_vehicles = Vehicle.objects.filter(status='available')
    
    # Check for maintenance due
    vehicles_with_alerts = []
    for vehicle in available_vehicles:
        alert = None
        latest_maintenance = MaintenanceRecord.objects.filter(vehicle=vehicle).order_by('-date_performed').first()
        
        if latest_maintenance:
            alert_level = 0

            # Check if mileage-based maintenance is due
            if latest_maintenance.next_service_mileage:
                if vehicle.mileage >= latest_maintenance.next_service_mileage:
                    alert = "Maintenance overdue!"
                    alert_level = 2
                elif vehicle.mileage >= latest_maintenance.next_service_mileage - 500:
                    alert = "Maintenance due soon"
                    alert_level = 1
            
            # Check if date-based maintenance is due
            if latest_maintenance.next_service_date:
                days_until = (latest_maintenance.next_service_date - localdate()).days
                if days_until <= 0 and alert_level < 2:
                    alert = "Maintenance overdue!"
                    alert_level = 2
                elif days_until <= 7 and alert_level < 1:
                    alert = "Maintenance due soon"
                    alert_level = 1
        
        vehicles_with_alerts.append({
            'vehicle': vehicle,
            'alert': alert
        })
    
    context = {
        'vehicles_with_alerts': vehicles_with_alerts
    }
    return render(request, 'core/homepage.html', context)


class CustomLoginView(auth_views.LoginView):
    """Custom LoginView that preserves safe `next` redirects and sends staff
    users to the admin index after login when appropriate.
    """

    def get_success_url(self):
        # Respect the next parameter if present and safe
        redirect_to = self.get_redirect_url()
        if redirect_to and url_has_allowed_host_and_scheme(redirect_to, allowed_hosts={self.request.get_host()}):
            return redirect_to

        # If no safe next provided, redirect staff users to admin index
        user = getattr(self.request, 'user', None)
        if user and user.is_authenticated and user.is_staff:
            return reverse('admin:index')

        # Fallback to default
        return resolve_url(self.get_default_redirect_url())

@login_required
def my_requests(request):
    """User's personal request history"""
    user_requests = BorrowingRequest.objects.filter(requester=request.user)
    context = {
        'requests': user_requests
    }
    return render(request, 'core/my_requests.html', context)


def _get_request_form_data(post_data):
    """Normalize the borrowing-request fields shared by create and edit."""
    return {
        'purpose': post_data.get('purpose', '').strip(),
        'date_needed': post_data.get('date_needed', '').strip(),
        'time_needed': post_data.get('time_needed', '').strip(),
        'expected_return_date': post_data.get('expected_return_date', '').strip(),
        'expected_return_time': post_data.get('expected_return_time', '').strip(),
    }


def _validate_request_form(vehicle, form_data, exclude_request_id=None):
    """Validate request scheduling and return parsed values or an error."""
    if not all(form_data.values()):
        return None, 'Please complete all required fields.'

    try:
        start_date = datetime.strptime(form_data['date_needed'], '%Y-%m-%d').date()
        end_date = datetime.strptime(form_data['expected_return_date'], '%Y-%m-%d').date()
        start_time = datetime.strptime(form_data['time_needed'], '%H:%M').time()
        end_time = datetime.strptime(form_data['expected_return_time'], '%H:%M').time()
    except ValueError:
        return None, 'Please enter valid dates and times in the correct format.'

    if end_date < start_date:
        return None, 'The expected return date must be the same day or after the start date.'

    if end_date == start_date and end_time < start_time:
        return None, 'The expected return time must be the same or later than the start time for the selected date.'

    current_timezone = timezone.get_current_timezone()
    request_start = timezone.make_aware(datetime.combine(start_date, start_time), current_timezone)
    request_end = timezone.make_aware(datetime.combine(end_date, end_time), current_timezone)
    if request_start < timezone.now():
        return None, 'The requested start date and time must be in the future.'

    overlapping = BorrowingRequest.objects.filter(
        vehicle=vehicle,
        status='approved',
        date_needed__lte=end_date,
        expected_return_date__gte=start_date,
    )
    if exclude_request_id is not None:
        overlapping = overlapping.exclude(id=exclude_request_id)

    for approved_request in overlapping:
        approved_start = timezone.make_aware(
            datetime.combine(approved_request.date_needed, approved_request.time_needed),
            current_timezone,
        )
        approved_end = timezone.make_aware(
            datetime.combine(approved_request.expected_return_date, approved_request.expected_return_time),
            current_timezone,
        )
        if request_start < approved_end and request_end > approved_start:
            return None, (
                f'This vehicle is already booked from {approved_request.date_needed} '
                f'{approved_request.time_needed} to {approved_request.expected_return_date} '
                f'{approved_request.expected_return_time}. Please choose different dates and times.'
            )

    return {
        'date_needed': start_date,
        'time_needed': start_time,
        'expected_return_date': end_date,
        'expected_return_time': end_time,
    }, None

@login_required
def request_vehicle(request, vehicle_id):
    """Submit a borrowing request for a specific vehicle"""
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)

    if vehicle.status != 'available':
        messages.error(request, 'This vehicle is not currently available for request.')
        vehicle_detail_url = request.build_absolute_uri(reverse('vehicle_detail', args=[vehicle.id]))
        return redirect(vehicle_detail_url)
    
    if request.method == 'POST':
        form_data = _get_request_form_data(request.POST)
        parsed_schedule, validation_error = _validate_request_form(vehicle, form_data)
        if validation_error:
            messages.error(request, validation_error)
            return render(request, 'core/request_form.html', {'vehicle': vehicle, **form_data})

        BorrowingRequest.objects.create(
            requester=request.user,
            vehicle=vehicle,
            purpose=form_data['purpose'],
            status='pending',
            **parsed_schedule,
        )

        messages.success(request, f'Request for {vehicle.plate_number} submitted successfully!')
        return redirect('my_requests')

    context = {
        'vehicle': vehicle
    }
    return render(request, 'core/request_form.html', context)


@login_required
def edit_request(request, request_id):
    """Allow a requester to edit their own request while it is pending."""
    borrowing_request = get_object_or_404(
        BorrowingRequest.objects.select_related('vehicle'),
        id=request_id,
        requester=request.user,
    )
    if borrowing_request.status != 'pending':
        messages.error(request, 'Only pending requests can be edited.')
        return redirect('my_requests')

    vehicle = borrowing_request.vehicle
    if request.method == 'POST':
        form_data = _get_request_form_data(request.POST)
        parsed_schedule, validation_error = _validate_request_form(
            vehicle,
            form_data,
            exclude_request_id=borrowing_request.id,
        )
        if validation_error:
            messages.error(request, validation_error)
            return render(request, 'core/request_form.html', {
                'vehicle': vehicle,
                'borrowing_request': borrowing_request,
                'editing': True,
                **form_data,
            })

        borrowing_request.purpose = form_data['purpose']
        for field, value in parsed_schedule.items():
            setattr(borrowing_request, field, value)
        borrowing_request.save(update_fields=[
            'purpose',
            'date_needed',
            'time_needed',
            'expected_return_date',
            'expected_return_time',
        ])
        messages.success(request, f'Request for {vehicle.plate_number} updated successfully.')
        return redirect('my_requests')

    context = {
        'vehicle': vehicle,
        'borrowing_request': borrowing_request,
        'editing': True,
        'purpose': borrowing_request.purpose,
        'date_needed': borrowing_request.date_needed.isoformat(),
        'time_needed': borrowing_request.time_needed.strftime('%H:%M'),
        'expected_return_date': borrowing_request.expected_return_date.isoformat(),
        'expected_return_time': borrowing_request.expected_return_time.strftime('%H:%M'),
    }
    return render(request, 'core/request_form.html', context)


@login_required
@require_POST
def delete_request(request, request_id):
    """Allow a requester to withdraw their own request while it is pending."""
    borrowing_request = get_object_or_404(
        BorrowingRequest,
        id=request_id,
        requester=request.user,
    )
    if borrowing_request.status != 'pending':
        messages.error(request, 'Only pending requests can be deleted.')
        return redirect('my_requests')

    plate_number = borrowing_request.vehicle.plate_number
    borrowing_request.delete()
    messages.success(request, f'Request for {plate_number} deleted.')
    return redirect('my_requests')


def register(request):
    """New account signup - accounts start inactive until an admin approves them"""
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            messages.success(request, 'Account created! An admin needs to approve it before you can log in.')
            return redirect('login')
    else:
        form = StaffRegistrationForm()

    context = {'form': form}
    return render(request, 'core/register.html', context)


def vehicle_detail(request, vehicle_id):
    """Show vehicle details and booking calendar"""
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)
    
    # Get all APPROVED requests for this vehicle
    approved_requests = BorrowingRequest.objects.filter(
        vehicle=vehicle,
        status='approved'
    ).order_by('date_needed')
    
    # Create list of booked date ranges
    booked_dates = []
    for req in approved_requests:
        booked_dates.append({
            'start': req.date_needed,
            'end': req.expected_return_date,
            'requester': req.requester.username
        })
    
    # Get maintenance history
    maintenance_records = MaintenanceRecord.objects.filter(vehicle=vehicle).order_by('-date_performed')[:5]
    
    # Get driver logs
    driver_logs = DriverLog.objects.filter(vehicle=vehicle)[:10]  # Last 10 trips
    
    context = {
        'vehicle': vehicle,
        'booked_dates': booked_dates,
        'maintenance_records': maintenance_records,
        'driver_logs': driver_logs,
    }
    return render(request, 'core/vehicle_detail.html', context)

@login_required
def admin_reports(request):
    """Admin reports and analytics page"""
    
    # Only allow staff/admin to access
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('homepage')
    
    # Get all vehicles
    all_vehicles = Vehicle.objects.all()
    
    # Request statistics
    total_requests = BorrowingRequest.objects.count()
    pending_requests = BorrowingRequest.objects.filter(status='pending').count()
    approved_requests = BorrowingRequest.objects.filter(status='approved').count()
    
    # Vehicle utilization (count requests per vehicle)
    vehicle_usage = BorrowingRequest.objects.values(
        'vehicle__plate_number'
    ).annotate(
        request_count=Count('id')
    ).order_by('-request_count')[:5]  # Top 5 most used
    
    # Maintenance costs
    total_maintenance_cost = MaintenanceRecord.objects.aggregate(
        total=Sum('cost')
    )['total'] or 0
    
    recent_maintenance = MaintenanceRecord.objects.all()[:10]
    
    # Driver activity
    total_trips = DriverLog.objects.count()
    active_drivers = DriverLog.objects.values(
        'driver__username'
    ).annotate(
        trip_count=Count('id')
    ).order_by('-trip_count')[:5]

    # Inventory summary
    low_stock_items = InventoryItem.objects.filter(quantity__lte=F('minimum_quantity'))
    out_of_stock_items = InventoryItem.objects.filter(quantity=0)
    total_inventory_value = InventoryItem.objects.aggregate(
        total=Sum(F('quantity') * F('unit_price'))
    )['total'] or 0
    
    context = {
        'total_vehicles': all_vehicles.count(),
        'available_vehicles': all_vehicles.filter(status='available').count(),
        'in_use_vehicles': all_vehicles.filter(status='in_use').count(),
        'maintenance_vehicles': all_vehicles.filter(status='maintenance').count(),
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
        'vehicle_usage': vehicle_usage,
        'total_maintenance_cost': total_maintenance_cost,
        'recent_maintenance': recent_maintenance,
        'total_trips': total_trips,
        'active_drivers': active_drivers,
        'low_stock_items': low_stock_items,
        'out_of_stock_items': out_of_stock_items,
        'total_inventory_value': total_inventory_value,
    }
    return render(request, 'core/admin_reports.html', context)


@login_required
def staff_requests(request):
    """Staff page for reviewing and acting on borrowing requests."""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('homepage')

    pending_requests = BorrowingRequest.objects.filter(status='pending').order_by('date_needed', 'time_needed')
    recent_requests = BorrowingRequest.objects.exclude(status='pending').order_by('-created_at')[:20]

    context = {
        'pending_requests': pending_requests,
        'recent_requests': recent_requests,
    }
    return render(request, 'core/staff_requests.html', context)


@login_required
def update_request_status(request, request_id, action):
    """Approve or reject a borrowing request from the staff interface."""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('homepage')

    borrowing_request = get_object_or_404(BorrowingRequest, id=request_id)
    if request.method != 'POST':
        return redirect('staff_requests')

    if action == 'approve':
        borrowing_request.status = 'approved'
        borrowing_request.approved_by = request.user
        messages.success(request, f'Request for {borrowing_request.vehicle.plate_number} approved.')
    elif action == 'reject':
        borrowing_request.status = 'rejected'
        borrowing_request.approved_by = request.user
        messages.success(request, f'Request for {borrowing_request.vehicle.plate_number} rejected.')
    else:
        messages.error(request, 'Unknown action.')
        return redirect('staff_requests')

    borrowing_request.save()
    return redirect('staff_requests')
