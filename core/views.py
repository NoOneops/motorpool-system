from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from vehicles.models import Vehicle
from borrowing.models import BorrowingRequest

def homepage(request):
    """Homepage - shows available vehicles"""
    from maintenance.models import MaintenanceRecord
    from datetime import date, timedelta
    
    available_vehicles = Vehicle.objects.filter(status='available')
    
    # Check for maintenance due
    vehicles_with_alerts = []
    for vehicle in available_vehicles:
        alert = None
        latest_maintenance = MaintenanceRecord.objects.filter(vehicle=vehicle).first()
        
        if latest_maintenance:
            # Check if mileage-based maintenance is due
            if latest_maintenance.next_service_mileage:
                if vehicle.mileage >= latest_maintenance.next_service_mileage:
                    alert = "Maintenance overdue!"
                elif vehicle.mileage >= latest_maintenance.next_service_mileage - 500:
                    alert = "Maintenance due soon"
            
            # Check if date-based maintenance is due
            if latest_maintenance.next_service_date:
                days_until = (latest_maintenance.next_service_date - date.today()).days
                if days_until <= 0:
                    alert = "Maintenance overdue!"
                elif days_until <= 7:
                    alert = "Maintenance due soon"
        
        vehicles_with_alerts.append({
            'vehicle': vehicle,
            'alert': alert
        })
    
    context = {
        'vehicles_with_alerts': vehicles_with_alerts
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
    maintenance_records = MaintenanceRecord.objects.filter(vehicle=vehicle)[:5]
    
    # Get driver logs
    from driver_logs.models import DriverLog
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
    from django.db.models import Count, Sum
    from maintenance.models import MaintenanceRecord
    from driver_logs.models import DriverLog
    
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
    from inventory.models import InventoryItem
    low_stock_items = InventoryItem.objects.filter(quantity__lte=models.F('minimum_quantity'))
    out_of_stock_items = InventoryItem.objects.filter(quantity=0)
    total_inventory_value = InventoryItem.objects.aggregate(
        total=Sum(models.F('quantity') * models.F('unit_price'))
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
        'total_trips': total_trips,
        'active_drivers': active_drivers,
        'low_stock_items': low_stock_items,
        'out_of_stock_items': out_of_stock_items,
        'total_inventory_value': total_inventory_value,
    }
    return render(request, 'core/admin_reports.html', context)