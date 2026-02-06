#!/usr/bin/env python3
"""
Demo 2: Test Failure After Refactoring
Bug: Tests pass individually but fail when run together
"""

import unittest
from datetime import datetime, timedelta

# Shopping cart implementation (recently refactored)
class ShoppingCart:
    # BUG: Class variable instead of instance variable
    # This causes state to be shared across all instances
    items = []
    
    def __init__(self, customer_id):
        self.customer_id = customer_id
        self.created_at = datetime.now()
    
    def add_item(self, product_id, quantity, price):
        """Add item to cart"""
        self.items.append({
            'product_id': product_id,
            'quantity': quantity,
            'price': price
        })
    
    def get_total(self):
        """Calculate cart total"""
        return sum(item['price'] * item['quantity'] for item in self.items)
    
    def get_item_count(self):
        """Get total number of items"""
        return len(self.items)
    
    def clear(self):
        """Clear all items from cart"""
        self.items = []

# Discount calculator (working correctly)
class DiscountCalculator:
    @staticmethod
    def apply_discount(total, discount_percent):
        """Apply percentage discount to total"""
        return total * (1 - discount_percent / 100)

# Tests that demonstrate the bug
class TestShoppingCart(unittest.TestCase):
    
    def test_add_single_item(self):
        """Test adding a single item to cart"""
        cart = ShoppingCart('customer_1')
        cart.add_item('prod_123', 2, 10.00)
        
        self.assertEqual(cart.get_item_count(), 1)
        self.assertEqual(cart.get_total(), 20.00)
        print("✓ Test 1 passed: Single item")
    
    def test_add_multiple_items(self):
        """Test adding multiple items to cart"""
        cart = ShoppingCart('customer_2')
        cart.add_item('prod_456', 1, 15.00)
        cart.add_item('prod_789', 3, 5.00)
        
        self.assertEqual(cart.get_item_count(), 2)
        self.assertEqual(cart.get_total(), 30.00)
        print("✓ Test 2 passed: Multiple items")
    
    def test_empty_cart(self):
        """Test empty cart has zero total"""
        cart = ShoppingCart('customer_3')
        
        self.assertEqual(cart.get_item_count(), 0)
        self.assertEqual(cart.get_total(), 0.00)
        print("✓ Test 3 passed: Empty cart")
    
    def test_clear_cart(self):
        """Test clearing cart removes all items"""
        cart = ShoppingCart('customer_4')
        cart.add_item('prod_111', 5, 2.00)
        cart.clear()
        
        self.assertEqual(cart.get_item_count(), 0)
        self.assertEqual(cart.get_total(), 0.00)
        print("✓ Test 4 passed: Clear cart")

class TestDiscountCalculator(unittest.TestCase):
    
    def test_apply_discount(self):
        """Test discount calculation"""
        total = 100.00
        discounted = DiscountCalculator.apply_discount(total, 10)
        
        self.assertEqual(discounted, 90.00)
        print("✓ Test 5 passed: Discount calculation")

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Running tests individually (will pass):")
    print("="*60 + "\n")
    
    # Run each test individually - they pass!
    suite = unittest.TestLoader().loadTestsFromTestCase(TestShoppingCart)
    for test in suite:
        result = unittest.TextTestRunner(verbosity=0).run(test)
    
    print("\n" + "="*60)
    print("Running all tests together (will fail):")
    print("="*60 + "\n")
    
    # Run all tests together - they fail!
    unittest.main(verbosity=2, exit=False)
    
    # Expected: All tests pass
    # Actual: Tests fail when run together due to shared state
    # Error: AssertionError: 0 != 2 (or similar)
