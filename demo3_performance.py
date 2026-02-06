#!/usr/bin/env python3
"""
Demo 3: Performance Problem - Architectural Issue
Bug: Dashboard loads slowly, multiple fix attempts failed
This demonstrates when to question architecture (3+ fixes failed)
"""

import time
import random
from datetime import datetime, timedelta

# Original implementation (slow)
class UserDashboard:
    def __init__(self, user_id):
        self.user_id = user_id
        self.db = Database()
    
    def load_dashboard(self):
        """Load user dashboard with all widgets"""
        start = time.time()
        
        # Load each widget separately (N+1 query problem)
        profile = self.load_profile()
        recent_orders = self.load_recent_orders()
        recommendations = self.load_recommendations()
        notifications = self.load_notifications()
        activity_feed = self.load_activity_feed()
        
        elapsed = time.time() - start
        print(f"Dashboard loaded in {elapsed:.2f}s")
        
        return {
            'profile': profile,
            'recent_orders': recent_orders,
            'recommendations': recommendations,
            'notifications': notifications,
            'activity_feed': activity_feed,
            'load_time': elapsed
        }
    
    def load_profile(self):
        """Load user profile"""
        return self.db.query(f"SELECT * FROM users WHERE id = {self.user_id}")
    
    def load_recent_orders(self):
        """Load recent orders"""
        orders = self.db.query(f"SELECT * FROM orders WHERE user_id = {self.user_id} LIMIT 10")
        # BUG: For each order, fetch order items separately (N+1)
        for order in orders:
            order['items'] = self.db.query(f"SELECT * FROM order_items WHERE order_id = {order['id']}")
        return orders
    
    def load_recommendations(self):
        """Load product recommendations"""
        # BUG: Expensive computation done on every request
        all_products = self.db.query("SELECT * FROM products")
        user_history = self.db.query(f"SELECT product_id FROM order_items WHERE user_id = {self.user_id}")
        
        # Simulate complex recommendation algorithm
        recommendations = []
        for product in all_products:
            if product['id'] not in [h['product_id'] for h in user_history]:
                score = self._calculate_recommendation_score(product, user_history)
                recommendations.append({'product': product, 'score': score})
        
        return sorted(recommendations, key=lambda x: x['score'], reverse=True)[:5]
    
    def load_notifications(self):
        """Load user notifications"""
        return self.db.query(f"SELECT * FROM notifications WHERE user_id = {self.user_id} LIMIT 20")
    
    def load_activity_feed(self):
        """Load activity feed"""
        activities = self.db.query(f"SELECT * FROM activities WHERE user_id = {self.user_id} LIMIT 20")
        # BUG: For each activity, fetch related user info separately
        for activity in activities:
            activity['related_user'] = self.db.query(f"SELECT * FROM users WHERE id = {activity['related_user_id']}")
        return activities
    
    def _calculate_recommendation_score(self, product, user_history):
        """Simulate expensive recommendation calculation"""
        time.sleep(0.01)  # Simulate computation
        return random.random()

# Simulated database with realistic delays
class Database:
    def query(self, sql):
        """Simulate database query with network latency"""
        time.sleep(0.05)  # 50ms per query (realistic for remote DB)
        
        # Return mock data based on query
        if "users WHERE id" in sql:
            return {'id': 1, 'name': 'John Doe', 'email': 'john@example.com'}
        elif "orders WHERE user_id" in sql:
            return [
                {'id': i, 'total': 100 + i * 10, 'status': 'completed'}
                for i in range(10)
            ]
        elif "order_items WHERE order_id" in sql:
            return [
                {'id': j, 'product_id': j * 10, 'quantity': 1}
                for j in range(3)
            ]
        elif "products" in sql:
            return [
                {'id': k, 'name': f'Product {k}', 'price': 10 + k}
                for k in range(100)
            ]
        elif "notifications WHERE user_id" in sql:
            return [
                {'id': m, 'message': f'Notification {m}', 'read': False}
                for m in range(20)
            ]
        elif "activities WHERE user_id" in sql:
            return [
                {'id': n, 'action': f'Action {n}', 'related_user_id': n + 100}
                for n in range(20)
            ]
        elif "order_items WHERE user_id" in sql:
            return [{'product_id': p} for p in range(50)]
        else:
            return []

# Previous "fix" attempts that didn't solve the root problem:
# Fix #1: Added caching to profile (helped slightly, but still slow)
# Fix #2: Reduced LIMIT from 50 to 20 (minimal improvement)
# Fix #3: Added database indexes (helped, but still too slow)
# 
# After 3 failed fixes, we should question the architecture:
# - N+1 query pattern is fundamentally wrong
# - Synchronous loading of independent widgets is inefficient
# - Recommendation calculation should be pre-computed/cached
# - Need architectural refactor, not more band-aids

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Testing Dashboard Performance")
    print("="*60 + "\n")
    
    dashboard = UserDashboard(user_id=1)
    result = dashboard.load_dashboard()
    
    print(f"\nTotal queries executed: ~150+")
    print(f"Load time: {result['load_time']:.2f}s")
    print("\nExpected: < 500ms")
    print("Actual: 5-10 seconds")
    print("\n⚠️  After 3 fix attempts, this indicates an architectural problem")
    print("    Need to refactor to: batch queries, async loading, pre-computed data")
