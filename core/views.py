from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from vehicles.models import Vehicle
from borrowing.models import BorrowingRequest

def homepage(request):
    """Homepage - shows available vehicles"""
    available_vehicles = Vehicle.objects.filter(status='available')
    context = {
        'vehicles': available_vehicles
    }
    return render(request, 'core/homepage.html', context)

@login_required
def my_requests(request):
    """User's personal request history"""
    user_requests = BorrowingRequest.objects.filter(requester=request.user)
    context = {
        'requests': user_requests
    }
    return render(request, 'core/my_requests.html', context)

@login_required
def request_vehicle(request, vehicle_id):
    """Submit a borrowing request for a specific vehicle"""
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)
    
    if request.method == 'POST':
        # Get form data
        purpose = request.POST.get('purpose')
        date_needed = request.POST.get('date_needed')
        time_needed = request.POST.get('time_needed')
        expected_return_date = request.POST.get('expected_return_date')
        expected_return_time = request.POST.get('expected_return_time')
        
        # Convert string dates to date objects for comparison
        from datetime import datetime
        start_date = datetime.strptime(date_needed, '%Y-%m-%d').date()
        end_date = datetime.strptime(expected_return_date, '%Y-%m-%d').date()
        
        # Check for overlapping approved requests
        overlapping = BorrowingRequest.objects.filter(
            vehicle=vehicle,
            status='approved'
        ).filter(
            date_needed__lte=end_date,
            expected_return_date__gte=start_date
        )
        
        if overlapping.exists():
            # Get the conflicting dates
            conflict = overlapping.first()
            messages.error(
                request, 
                f'This vehicle is already booked from {conflict.date_needed} to {conflict.expected_return_date}. Please choose different dates.'
            )
            context = {'vehicle': vehicle}
            return render(request, 'core/request_form.html', context)
        
        # No overlap - create the request
        BorrowingRequest.objects.create(
            requester=request.user,
            vehicle=vehicle,
            purpose=purpose,
            date_needed=date_needed,
            time_needed=time_needed,
            expected_return_date=expected_return_date,
            expected_return_time=expected_return_time,
            status='pending'
        )
        
        messages.success(request, f'Request for {vehicle.plate_number} submitted successfully!')
        return redirect('my_requests')
    
    context = {
        'vehicle': vehicle
    }
    return render(request, 'core/request_form.html', context)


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
    from maintenance.models import MaintenanceRecord
    maintenance_records = MaintenanceRecord.objects.filter(vehicle=vehicle)[:5]  # Last 5 records
    
    context = {
        'vehicle': vehicle,
        'booked_dates': booked_dates,
        'maintenance_records': maintenance_records,
    }
    return render(request, 'core/vehicle_detail.html', context)