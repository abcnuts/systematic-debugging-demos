#!/usr/bin/env python3
"""
Demo 1: API Integration Bug - Multi-Component System
Bug: Payment processing fails silently in production
"""

import json
import os
from datetime import datetime

# Component 1: API Gateway (receives requests)
class APIGateway:
    def __init__(self):
        self.api_key = os.getenv('API_KEY')
    
    def process_payment_request(self, request_data):
        """Entry point for payment requests"""
        # Validate request
        if not request_data.get('amount'):
            return {'error': 'Missing amount'}
        
        # Forward to payment service
        payment_service = PaymentService()
        result = payment_service.process_payment(
            request_data['amount'],
            request_data.get('currency', 'USD'),
            request_data.get('customer_id')
        )
        return result

# Component 2: Payment Service (business logic)
class PaymentService:
    def __init__(self):
        self.processor = PaymentProcessor()
    
    def process_payment(self, amount, currency, customer_id):
        """Process payment with validation"""
        # Convert amount to cents
        amount_cents = int(float(amount) * 100)
        
        # Call payment processor
        transaction_id = self.processor.charge(
            amount_cents,
            currency,
            customer_id
        )
        
        if transaction_id:
            return {
                'success': True,
                'transaction_id': transaction_id,
                'timestamp': datetime.now().isoformat()
            }
        return {'success': False, 'error': 'Payment failed'}

# Component 3: Payment Processor (external API integration)
class PaymentProcessor:
    def __init__(self):
        self.api_key = os.getenv('PAYMENT_API_KEY')
        self.endpoint = os.getenv('PAYMENT_ENDPOINT')
    
    def charge(self, amount_cents, currency, customer_id):
        """Charge customer via external payment API"""
        # BUG: This is where the issue occurs
        # The external API requires api_key in headers
        # but we're not checking if it exists
        
        payload = {
            'amount': amount_cents,
            'currency': currency,
            'customer': customer_id,
            'api_key': self.api_key  # BUG: api_key might be None
        }
        
        # Simulate API call
        if self._call_external_api(payload):
            return f"txn_{datetime.now().timestamp()}"
        return None
    
    def _call_external_api(self, payload):
        """Simulate external API call"""
        # External API rejects requests with None api_key
        # but returns 200 with error in body (not status code)
        if payload.get('api_key') is None:
            # Silently fails - returns success status but error in body
            return False
        return True

# Test the system
if __name__ == '__main__':
    # Simulate production environment where env var might not be set
    # os.environ['PAYMENT_API_KEY'] = 'sk_test_123'  # This is missing!
    
    gateway = APIGateway()
    
    # Test case 1: Normal payment
    result = gateway.process_payment_request({
        'amount': '99.99',
        'currency': 'USD',
        'customer_id': 'cust_123'
    })
    
    print("Payment Result:", json.dumps(result, indent=2))
    
    # Expected: Success
    # Actual: Fails silently with {'success': False, 'error': 'Payment failed'}
