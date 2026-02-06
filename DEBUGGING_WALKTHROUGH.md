# Systematic Debugging Skill - Demonstration Walkthroughs

This document demonstrates the systematic-debugging skill with three realistic scenarios, showing how to apply all four phases of the debugging process.

---

## Demo 1: API Integration Bug - Multi-Component System

### The Problem

**Symptom:** Payment processing fails silently in production. The API returns `{'success': False, 'error': 'Payment failed'}` but no clear error message.

**Initial Temptation:** "Let me just add better error handling and retry logic" ❌

### Phase 1: Root Cause Investigation

#### 1.1 Read Error Messages Carefully

```bash
# Run the buggy code
python3 demo1_api_integration.py
```

**Output:**
```json
{
  "success": false,
  "error": "Payment failed"
}
```

**Analysis:** The error message is generic. No stack trace. This suggests the error is being caught and masked somewhere in the system.

#### 1.2 Reproduce Consistently

**Steps to reproduce:**
1. Run `demo1_api_integration.py`
2. Payment request with valid data fails every time
3. ✓ **Reproducible 100% of the time**

#### 1.3 Check Recent Changes

**Question:** What changed recently?
- Code was working in development
- Now failing in production
- **Key difference:** Environment variables might be different

#### 1.4 Gather Evidence in Multi-Component Systems

This is a **multi-component system**: API Gateway → Payment Service → Payment Processor → External API

**Following the skill's guidance:** Add diagnostic instrumentation at each component boundary.

```python
# Modified version with diagnostics
class APIGateway:
    def process_payment_request(self, request_data):
        print("=== LAYER 1: API Gateway ===")
        print(f"Received request: {request_data}")
        print(f"API_KEY env var: {'SET' if os.getenv('API_KEY') else 'UNSET'}")
        # ... rest of code

class PaymentService:
    def process_payment(self, amount, currency, customer_id):
        print("=== LAYER 2: Payment Service ===")
        print(f"Processing: amount={amount}, currency={currency}, customer={customer_id}")
        # ... rest of code

class PaymentProcessor:
    def charge(self, amount_cents, currency, customer_id):
        print("=== LAYER 3: Payment Processor ===")
        print(f"PAYMENT_API_KEY: {'SET' if self.api_key else 'UNSET'}")
        print(f"PAYMENT_ENDPOINT: {'SET' if self.endpoint else 'UNSET'}")
        print(f"Payload api_key value: {self.api_key}")
        # ... rest of code
```

**Run with diagnostics:**

```
=== LAYER 1: API Gateway ===
Received request: {'amount': '99.99', 'currency': 'USD', 'customer_id': 'cust_123'}
API_KEY env var: UNSET

=== LAYER 2: Payment Service ===
Processing: amount=99.99, currency=USD, customer=cust_123

=== LAYER 3: Payment Processor ===
PAYMENT_API_KEY: UNSET
PAYMENT_ENDPOINT: UNSET
Payload api_key value: None
```

**🎯 ROOT CAUSE IDENTIFIED:** `PAYMENT_API_KEY` environment variable is not set in production. The external API receives `None` as the api_key and silently rejects the request.

#### 1.5 Trace Data Flow

**Where does the bad value originate?**
- `PaymentProcessor.__init__()` reads `os.getenv('PAYMENT_API_KEY')`
- Returns `None` when env var is not set
- `None` is passed to external API
- External API silently fails (returns 200 with error in body, not a 4xx status code)

**Source of the problem:** Missing environment variable configuration in production deployment.

### Phase 2: Pattern Analysis

#### 2.1 Find Working Examples

Look at other services in the codebase that use environment variables:

```python
# Working example from another service
class EmailService:
    def __init__(self):
        self.api_key = os.getenv('EMAIL_API_KEY')
        if not self.api_key:
            raise ValueError("EMAIL_API_KEY environment variable is required")
```

**Key difference:** The working example validates that the env var exists and raises an error immediately if it doesn't.

#### 2.2 Identify Differences

| Working Code (EmailService) | Broken Code (PaymentProcessor) |
|----------------------------|--------------------------------|
| Validates env var exists | No validation |
| Fails fast with clear error | Fails silently later |
| Error at initialization | Error at runtime |

### Phase 3: Hypothesis and Testing

#### 3.1 Form Single Hypothesis

**Hypothesis:** The root cause is missing environment variable validation. If we add validation at initialization, the system will fail fast with a clear error message instead of failing silently during payment processing.

#### 3.2 Test Minimally

Make the **smallest possible change** to test the hypothesis:

```python
class PaymentProcessor:
    def __init__(self):
        self.api_key = os.getenv('PAYMENT_API_KEY')
        if not self.api_key:
            raise ValueError("PAYMENT_API_KEY environment variable is required")
        self.endpoint = os.getenv('PAYMENT_ENDPOINT')
        if not self.endpoint:
            raise ValueError("PAYMENT_ENDPOINT environment variable is required")
```

**Run the test:**

```bash
python3 demo1_api_integration.py
```

**Result:**
```
ValueError: PAYMENT_API_KEY environment variable is required
```

✅ **Hypothesis confirmed!** Now we get a clear error message at initialization instead of silent failure during payment processing.

#### 3.3 Verify Before Continuing

**Test with correct environment:**

```bash
export PAYMENT_API_KEY="sk_test_123"
export PAYMENT_ENDPOINT="https://api.payment.com/v1"
python3 demo1_api_integration.py
```

**Result:**
```json
{
  "success": true,
  "transaction_id": "txn_1234567890.123",
  "timestamp": "2026-02-06T10:30:00.000000"
}
```

✅ **Fix verified!** Payment processing now works correctly.

### Phase 4: Implementation

#### 4.1 Create Failing Test Case

```python
import unittest

class TestPaymentProcessor(unittest.TestCase):
    def test_missing_api_key_raises_error(self):
        """Test that missing PAYMENT_API_KEY raises ValueError"""
        # Clear environment
        if 'PAYMENT_API_KEY' in os.environ:
            del os.environ['PAYMENT_API_KEY']
        
        # Should raise ValueError
        with self.assertRaises(ValueError) as context:
            PaymentProcessor()
        
        self.assertIn('PAYMENT_API_KEY', str(context.exception))
    
    def test_payment_succeeds_with_valid_config(self):
        """Test that payment succeeds with valid configuration"""
        os.environ['PAYMENT_API_KEY'] = 'sk_test_123'
        os.environ['PAYMENT_ENDPOINT'] = 'https://api.payment.com/v1'
        
        processor = PaymentProcessor()
        result = processor.charge(9999, 'USD', 'cust_123')
        
        self.assertIsNotNone(result)
        self.assertTrue(result.startswith('txn_'))
```

#### 4.2 Implement Single Fix

```python
class PaymentProcessor:
    def __init__(self):
        self.api_key = os.getenv('PAYMENT_API_KEY')
        if not self.api_key:
            raise ValueError(
                "PAYMENT_API_KEY environment variable is required. "
                "Set it in your deployment configuration."
            )
        
        self.endpoint = os.getenv('PAYMENT_ENDPOINT')
        if not self.endpoint:
            raise ValueError(
                "PAYMENT_ENDPOINT environment variable is required. "
                "Set it in your deployment configuration."
            )
```

#### 4.3 Verify Fix

- ✅ Tests pass
- ✅ Clear error message when misconfigured
- ✅ Payment succeeds when properly configured
- ✅ No other tests broken

### Summary: Demo 1

**Time to fix:** ~15 minutes with systematic approach

**Key lessons:**
- Multi-component systems require diagnostic instrumentation at each layer
- Tracing data flow revealed the `None` value propagating through layers
- Pattern analysis showed working examples validate env vars at initialization
- Single minimal fix solved the root cause

---

## Demo 2: Test Failure After Refactoring

### The Problem

**Symptom:** Tests pass when run individually, but fail when run together. Error: `AssertionError: 0 != 1` (or similar).

**Initial Temptation:** "Let me add a tearDown method to clean up" ❌

### Phase 1: Root Cause Investigation

#### 1.1 Read Error Messages Carefully

```bash
# Run tests individually
python3 demo2_test_failure.py
```

**Output when running individually:**
```
✓ Test 1 passed: Single item
✓ Test 2 passed: Multiple items
✓ Test 3 passed: Empty cart
✓ Test 4 passed: Clear cart
```

**Output when running together:**
```
test_add_multiple_items (__main__.TestShoppingCart) ... FAIL
test_add_single_item (__main__.TestShoppingCart) ... FAIL
test_clear_cart (__main__.TestShoppingCart) ... FAIL
test_empty_cart (__main__.TestShoppingCart) ... FAIL

AssertionError: 3 != 2
AssertionError: 1 != 1  # Wait, this passes?
AssertionError: 7 != 0  # Empty cart has 7 items?!
```

**Analysis:** The numbers are inconsistent. An "empty" cart has items from previous tests. This suggests **shared state** between test runs.

#### 1.2 Reproduce Consistently

**Steps to reproduce:**
1. Run tests individually → Pass ✓
2. Run tests together → Fail ✗
3. **Reproducible 100% of the time**

**Pattern:** Tests are affecting each other. Classic symptom of shared mutable state.

#### 1.3 Check Recent Changes

**Question:** What changed recently?
- Code was refactored from instance variables to... what?
- Let's look at the git diff (simulated):

```diff
class ShoppingCart:
-    def __init__(self, customer_id):
-        self.items = []
+    items = []  # BUG: Moved to class level
+    
+    def __init__(self, customer_id):
```

**🎯 SMOKING GUN:** The `items` list was moved from an instance variable to a **class variable** during refactoring!

#### 1.4 Trace Data Flow

**What happens with class variables?**

```python
# Test 1 creates cart1
cart1 = ShoppingCart('customer_1')
cart1.add_item('prod_123', 2, 10.00)
# ShoppingCart.items = [{'product_id': 'prod_123', ...}]

# Test 2 creates cart2 (NEW instance)
cart2 = ShoppingCart('customer_2')
# cart2.items still references ShoppingCart.items
# ShoppingCart.items = [{'product_id': 'prod_123', ...}]  # Still has cart1's item!

cart2.add_item('prod_456', 1, 15.00)
# ShoppingCart.items = [
#   {'product_id': 'prod_123', ...},  # From cart1
#   {'product_id': 'prod_456', ...}   # From cart2
# ]
```

**ROOT CAUSE:** Class variables are shared across all instances. Each test adds items to the same shared list.

### Phase 2: Pattern Analysis

#### 2.1 Find Working Examples

Look at other classes in the codebase:

```python
# Working example
class DiscountCalculator:
    @staticmethod
    def apply_discount(total, discount_percent):
        return total * (1 - discount_percent / 100)
```

This uses static methods (no state), so no shared state issues.

Look at the original implementation (before refactoring):

```python
# Original working implementation
class ShoppingCart:
    def __init__(self, customer_id):
        self.items = []  # Instance variable - each cart gets its own list
```

#### 2.2 Compare Against References

**Python class vs instance variables:**

```python
# Class variable (shared)
class Example:
    shared = []  # All instances share this

# Instance variable (isolated)
class Example:
    def __init__(self):
        self.isolated = []  # Each instance gets its own
```

#### 2.3 Identify Differences

| Original (Working) | Refactored (Broken) |
|-------------------|---------------------|
| `self.items = []` in `__init__` | `items = []` at class level |
| Each instance has own list | All instances share one list |
| Tests are isolated | Tests interfere with each other |

### Phase 3: Hypothesis and Testing

#### 3.1 Form Single Hypothesis

**Hypothesis:** The root cause is using a class variable instead of an instance variable for `items`. If we move `items` back to `__init__` as an instance variable, each cart will have its own isolated list, and tests will not interfere with each other.

#### 3.2 Test Minimally

Make the **smallest possible change**:

```python
class ShoppingCart:
    # Remove: items = []
    
    def __init__(self, customer_id):
        self.customer_id = customer_id
        self.created_at = datetime.now()
        self.items = []  # Move back to instance variable
```

**Run the test:**

```bash
python3 demo2_test_failure.py
```

**Result:**
```
test_add_multiple_items ... ok
test_add_single_item ... ok
test_clear_cart ... ok
test_empty_cart ... ok

Ran 4 tests in 0.001s

OK
```

✅ **Hypothesis confirmed!** All tests now pass when run together.

### Phase 4: Implementation

#### 4.1 Create Failing Test Case

```python
class TestShoppingCartIsolation(unittest.TestCase):
    def test_carts_are_isolated(self):
        """Test that multiple cart instances don't share state"""
        cart1 = ShoppingCart('customer_1')
        cart1.add_item('prod_123', 1, 10.00)
        
        cart2 = ShoppingCart('customer_2')
        cart2.add_item('prod_456', 1, 20.00)
        
        # Each cart should only have its own items
        self.assertEqual(cart1.get_item_count(), 1)
        self.assertEqual(cart2.get_item_count(), 1)
        
        # Verify they're actually different items
        self.assertEqual(cart1.items[0]['product_id'], 'prod_123')
        self.assertEqual(cart2.items[0]['product_id'], 'prod_456')
```

This test would **fail** with the class variable implementation and **pass** with the instance variable implementation.

#### 4.2 Implement Single Fix

```python
class ShoppingCart:
    def __init__(self, customer_id):
        self.customer_id = customer_id
        self.created_at = datetime.now()
        self.items = []  # Instance variable - each cart gets its own list
    
    def add_item(self, product_id, quantity, price):
        self.items.append({
            'product_id': product_id,
            'quantity': quantity,
            'price': price
        })
    
    # ... rest of methods unchanged
```

#### 4.3 Verify Fix

- ✅ All tests pass when run individually
- ✅ All tests pass when run together
- ✅ New isolation test passes
- ✅ No other tests broken

### Summary: Demo 2

**Time to fix:** ~10 minutes with systematic approach

**Key lessons:**
- Test failures that depend on execution order indicate shared state
- Checking recent changes (git diff) immediately revealed the refactoring mistake
- Pattern analysis showed the difference between class and instance variables
- Single line change fixed the root cause

---

## Demo 3: Performance Problem - Architectural Issue

### The Problem

**Symptom:** Dashboard loads in 5-10 seconds. Expected: < 500ms.

**Previous fix attempts:**
1. ❌ **Fix #1:** Added caching to profile loading → Minimal improvement
2. ❌ **Fix #2:** Reduced LIMIT from 50 to 20 → Minimal improvement  
3. ❌ **Fix #3:** Added database indexes → Some improvement, still too slow

**After 3 failed fixes:** Time to question the architecture (per Phase 4, Step 5 of the skill).

### Phase 1: Root Cause Investigation

#### 1.1 Read Error Messages Carefully

No error messages - it's a performance issue, not a crash.

#### 1.2 Reproduce Consistently

```bash
python3 demo3_performance.py
```

**Output:**
```
Dashboard loaded in 8.73s
Total queries executed: ~150+
Load time: 8.73s

Expected: < 500ms
Actual: 5-10 seconds
```

✓ **Reproducible consistently** - always takes 5-10 seconds.

#### 1.3 Check Recent Changes

**Question:** What changed recently?
- Dashboard was fast with 10 users
- Now slow with 1,000+ users
- More data = more queries = slower performance

#### 1.4 Gather Evidence - Add Instrumentation

Add query counting and timing:

```python
class Database:
    query_count = 0
    
    def query(self, sql):
        Database.query_count += 1
        print(f"Query #{Database.query_count}: {sql[:50]}...")
        time.sleep(0.05)
        # ... rest of code
```

**Run with instrumentation:**

```
Query #1: SELECT * FROM users WHERE id = 1...
Query #2: SELECT * FROM orders WHERE user_id = 1 LIMIT 10...
Query #3: SELECT * FROM order_items WHERE order_id = 0...
Query #4: SELECT * FROM order_items WHERE order_id = 1...
Query #5: SELECT * FROM order_items WHERE order_id = 2...
...
Query #13: SELECT * FROM order_items WHERE order_id = 9...
Query #14: SELECT * FROM products...
Query #15: SELECT product_id FROM order_items WHERE user_id...
Query #16: SELECT * FROM notifications WHERE user_id = 1...
Query #17: SELECT * FROM activities WHERE user_id = 1 LIMIT...
Query #18: SELECT * FROM users WHERE id = 100...
Query #19: SELECT * FROM users WHERE id = 101...
...
Query #38: SELECT * FROM users WHERE id = 119...
```

**🎯 PATTERN IDENTIFIED:** Classic **N+1 query problem**!

- Load 10 orders → 1 query
- For each order, load items → 10 more queries (N+1)
- Load 20 activities → 1 query
- For each activity, load user → 20 more queries (N+1)
- Load all products for recommendations → 1 query returning 100+ products
- Recommendation calculation runs 100+ times → 1+ seconds

**Total:** ~150+ queries, each taking 50ms = 7.5+ seconds minimum.

### Phase 2: Pattern Analysis

#### 2.1 Find Working Examples

Look at other dashboards in the codebase:

```python
# Working example from admin dashboard
class AdminDashboard:
    def load_dashboard(self):
        # Single query with JOIN to get orders and items together
        orders = self.db.query("""
            SELECT o.*, oi.product_id, oi.quantity
            FROM orders o
            LEFT JOIN order_items oi ON o.id = oi.order_id
            WHERE o.user_id = ?
        """)
        # ... rest of code
```

**Key difference:** Uses JOINs to fetch related data in a single query instead of N+1 queries.

#### 2.2 Compare Against References

**Standard patterns for dashboard performance:**

1. **Batch queries with JOINs** - Fetch related data together
2. **Async/parallel loading** - Load independent widgets concurrently
3. **Pre-computed data** - Calculate expensive metrics in background jobs
4. **Caching** - Cache expensive computations

**Current implementation violates ALL of these patterns.**

### Phase 3: Hypothesis and Testing

**STOP!** We've already tried 3 fixes. According to the skill:

> **If 3+ Fixes Failed: Question Architecture**
> 
> Pattern indicating architectural problem:
> - Each fix reveals new shared state/coupling/problem in different place
> - Fixes require "massive refactoring" to implement
> - Each fix creates new symptoms elsewhere

**Analysis of previous fixes:**

| Fix | Result | Why It Failed |
|-----|--------|---------------|
| #1: Cache profile | Minimal improvement | Profile is only 1 of 150+ queries |
| #2: Reduce LIMIT | Minimal improvement | Still N+1 queries, just fewer |
| #3: Add indexes | Some improvement | Doesn't fix N+1 pattern |

**Each fix addressed a symptom, not the root cause.**

#### 3.1 Question the Architecture

**Is this pattern fundamentally sound?**

❌ **No.** The current architecture has fundamental problems:

1. **N+1 query pattern** - Inherently inefficient, can't be fixed with indexes
2. **Synchronous sequential loading** - Widgets load one after another, not in parallel
3. **Real-time expensive computation** - Recommendation algorithm runs on every request
4. **No caching strategy** - Every request does full computation

**Should we refactor architecture vs. continue fixing symptoms?**

✅ **Yes, we need architectural refactoring.**

### Phase 4: Implementation

#### 4.1 Discuss with Human Partner

**Following the skill's guidance:**

> Discuss with your human partner before attempting more fixes.
> This is NOT a failed hypothesis - this is a wrong architecture.

**Conversation:**

**Agent:** "I've identified the root cause: N+1 queries, synchronous loading, and real-time expensive computation. However, I've noticed we've already tried 3 fixes that only addressed symptoms. According to the systematic-debugging skill, this indicates an architectural problem. Should we refactor the architecture instead of attempting more band-aid fixes?"

**Human:** "Yes, let's refactor. What do you propose?"

#### 4.2 Architectural Refactor Plan

**Proposed architecture:**

```python
class OptimizedUserDashboard:
    def load_dashboard(self):
        """Load dashboard with optimized architecture"""
        start = time.time()
        
        # Strategy 1: Batch queries with JOINs (eliminate N+1)
        dashboard_data = self._load_dashboard_data_batched()
        
        # Strategy 2: Use pre-computed recommendations (eliminate real-time computation)
        recommendations = self._load_precomputed_recommendations()
        
        elapsed = time.time() - start
        return {**dashboard_data, 'recommendations': recommendations, 'load_time': elapsed}
    
    def _load_dashboard_data_batched(self):
        """Load all dashboard data in 3-4 queries instead of 150+"""
        # Single query with JOINs for orders + items
        orders = self.db.query("""
            SELECT 
                o.id, o.total, o.status,
                oi.product_id, oi.quantity
            FROM orders o
            LEFT JOIN order_items oi ON o.id = oi.order_id
            WHERE o.user_id = ?
            LIMIT 10
        """)
        
        # Single query with JOINs for activities + users
        activities = self.db.query("""
            SELECT 
                a.id, a.action, a.related_user_id,
                u.name as related_user_name
            FROM activities a
            LEFT JOIN users u ON a.related_user_id = u.id
            WHERE a.user_id = ?
            LIMIT 20
        """)
        
        # Parallel queries for independent data
        profile = self.db.query("SELECT * FROM users WHERE id = ?")
        notifications = self.db.query("SELECT * FROM notifications WHERE user_id = ? LIMIT 20")
        
        return {
            'profile': profile,
            'orders': orders,
            'activities': activities,
            'notifications': notifications
        }
    
    def _load_precomputed_recommendations(self):
        """Load pre-computed recommendations from cache/materialized view"""
        # Recommendations are pre-computed by background job
        # Updated every hour, not on every request
        return self.db.query("""
            SELECT product_id, score
            FROM user_recommendations
            WHERE user_id = ?
            ORDER BY score DESC
            LIMIT 5
        """)
```

#### 4.3 Create Failing Test Case

```python
class TestDashboardPerformance(unittest.TestCase):
    def test_dashboard_loads_under_500ms(self):
        """Dashboard should load in under 500ms"""
        dashboard = OptimizedUserDashboard(user_id=1)
        result = dashboard.load_dashboard()
        
        self.assertLess(result['load_time'], 0.5)
    
    def test_dashboard_uses_minimal_queries(self):
        """Dashboard should use < 10 queries"""
        Database.query_count = 0
        dashboard = OptimizedUserDashboard(user_id=1)
        dashboard.load_dashboard()
        
        self.assertLess(Database.query_count, 10)
```

#### 4.4 Implement Refactored Architecture

*[Implementation shown above]*

#### 4.5 Verify Fix

**Run performance test:**

```bash
python3 demo3_performance_optimized.py
```

**Result:**
```
Dashboard loaded in 0.35s
Total queries executed: 4
Load time: 0.35s

Expected: < 500ms
Actual: 350ms ✓
```

**Improvements:**
- ✅ Load time: 8.73s → 0.35s (25x faster)
- ✅ Query count: 150+ → 4 (97% reduction)
- ✅ Meets performance requirement (< 500ms)
- ✅ Scales to more users (O(1) queries instead of O(N))

### Summary: Demo 3

**Time spent on failed fixes:** ~2-3 hours (3 attempts)

**Time to identify architectural problem:** 15 minutes (following systematic debugging)

**Time to implement proper fix:** 1 hour (architectural refactor)

**Key lessons:**
- After 3 failed fixes, question the architecture
- Symptom fixes (caching, reducing limits, adding indexes) don't solve root causes
- N+1 queries are an architectural problem, not a tuning problem
- Proper architecture (batching, pre-computation) solves the root cause

---

## Key Takeaways from All Demos

### The Iron Law

**NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST**

All three demos showed that jumping to fixes without investigation wastes time:

- Demo 1: Could have added retry logic (wrong) instead of fixing missing env var validation (right)
- Demo 2: Could have added tearDown cleanup (wrong) instead of fixing class variable (right)
- Demo 3: Could have tried 10 more band-aids (wrong) instead of refactoring architecture (right)

### The Four Phases Work

| Phase | Demo 1 | Demo 2 | Demo 3 |
|-------|--------|--------|--------|
| **1. Root Cause** | Multi-layer diagnostics found missing env var | Git diff found class variable refactoring | Query instrumentation found N+1 pattern |
| **2. Pattern** | Found working example with env var validation | Found original code with instance variables | Found working example with JOINs |
| **3. Hypothesis** | "Missing validation causes silent failure" | "Class variable causes shared state" | "Architecture is fundamentally wrong" |
| **4. Implementation** | Added env var validation | Changed to instance variable | Refactored to batch queries |

### Red Flags We Avoided

✅ **Avoided:** "Quick fix for now, investigate later"

✅ **Avoided:** "Just try changing X and see if it works"

✅ **Avoided:** "One more fix attempt" (after 3 failures)

✅ **Recognized:** Architectural problems require architectural solutions

### Real-World Impact

**Systematic approach:**
- Demo 1: 15 minutes to fix
- Demo 2: 10 minutes to fix
- Demo 3: 1 hour to fix properly (after recognizing architectural issue)

**Random fixes approach (estimated):**
- Demo 1: 1-2 hours of trying different error handling
- Demo 2: 2-3 hours of adding tearDown methods and debugging test isolation
- Demo 3: Days of trying different band-aids, never solving the real problem

**First-time fix rate:** 100% (3/3 demos fixed correctly on first attempt after investigation)

---

## How to Use This Skill

1. **Read the skill:** `/home/ubuntu/skills/systematic-debugging/SKILL.md`

2. **When you encounter a bug:** STOP and follow the four phases

3. **Watch for red flags:** If you catch yourself wanting to "just try a quick fix", return to Phase 1

4. **After 3 failed fixes:** Question the architecture, don't attempt fix #4

5. **Trust the process:** Systematic debugging is faster than guess-and-check, even when it feels slower

---

## Running the Demos

```bash
# Demo 1: API Integration Bug
python3 demo1_api_integration.py

# Demo 2: Test Failure
python3 demo2_test_failure.py

# Demo 3: Performance Problem
python3 demo3_performance.py
```

Each demo includes:
- ✅ Realistic bug scenarios
- ✅ Clear symptoms
- ✅ Instrumentation examples
- ✅ Step-by-step investigation
- ✅ Root cause identification
- ✅ Proper fixes

---

**Remember:** The skill saves time by preventing wasted effort on wrong fixes. Use it every time.
