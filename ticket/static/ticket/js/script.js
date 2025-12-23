document.addEventListener('DOMContentLoaded', function() {
    // Set minimum date for booking (today)
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('date')?.setAttribute('min', today);
    
    // Autocomplete for source and destination
    const sourceInput = document.getElementById('source');
    const destinationInput = document.getElementById('destination');
    
    if (sourceInput) {
        sourceInput.addEventListener('input', function() {
            fetch(`/get-cities/?term=${this.value}`)
                .then(response => response.json())
                .then(data => {
                    // Implement autocomplete dropdown here
                    console.log('Cities:', data);
                });
        });
    }
    
    if (destinationInput) {
        destinationInput.addEventListener('input', function() {
            fetch(`/get-cities/?term=${this.value}`)
                .then(response => response.json())
                .then(data => {
                    // Implement autocomplete dropdown here
                    console.log('Cities:', data);
                });
        });
    }
    
    // Seat selection
    const seats = document.querySelectorAll('.seat:not(.booked):not(.driver-seat)');
    seats.forEach(seat => {
        seat.addEventListener('click', function() {
            if (this.classList.contains('selected')) {
                this.classList.remove('selected');
            } else {
                this.classList.add('selected');
            }
        });
    });
    
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            let valid = true;
            const requiredFields = this.querySelectorAll('[required]');
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    valid = false;
                    field.classList.add('is-invalid');
                } else {
                    field.classList.remove('is-invalid');
                }
            });
            
            if (!valid) {
                e.preventDefault();
                alert('Please fill in all required fields.');
            }
        });
    });
    
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Ticket download button
    const downloadBtn = document.getElementById('download-ticket');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', function() {
            // In a real app, this would generate a PDF
            alert('Ticket download will be implemented with PDF generation');
        });
    }
    
    // Payment form handling
    const paymentForm = document.getElementById('payment-form');
    if (paymentForm) {
        paymentForm.addEventListener('submit', function(e) {
            e.preventDefault();
            // In a real app, integrate with Razorpay here
            alert('Payment processing will be implemented with Razorpay integration');
            this.submit();
        });
    }
});

// Animation for elements
function animateOnScroll() {
    const elements = document.querySelectorAll('.animate-on-scroll');
    
    elements.forEach(element => {
        const elementPosition = element.getBoundingClientRect().top;
        const screenPosition = window.innerHeight / 1.3;
        
        if (elementPosition < screenPosition) {
            element.classList.add('animated');
        }
    });
}

window.addEventListener('scroll', animateOnScroll);
