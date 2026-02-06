# Systematic Debugging - Quick Reference Card

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

## The Four Phases (Must Complete in Order)

### Phase 1: Root Cause Investigation ⚠️ START HERE

- [ ] **Read error messages carefully** - Don't skip past them
- [ ] **Reproduce consistently** - Can you trigger it reliably?
- [ ] **Check recent changes** - What changed that could cause this?
- [ ] **Gather evidence** - Add diagnostic instrumentation at component boundaries
- [ ] **Trace data flow** - Where does the bad value originate?

**✅ Success criteria:** You understand WHAT and WHY

### Phase 2: Pattern Analysis

- [ ] **Find working examples** - Similar working code in same codebase
- [ ] **Compare against references** - Read reference implementation COMPLETELY
- [ ] **Identify differences** - What's different between working and broken?
- [ ] **Understand dependencies** - What does this need to work?

**✅ Success criteria:** You've identified the key differences

### Phase 3: Hypothesis and Testing

- [ ] **Form single hypothesis** - "I think X is the root cause because Y"
- [ ] **Test minimally** - SMALLEST possible change, one variable at a time
- [ ] **Verify before continuing** - Did it work? If not, form NEW hypothesis
- [ ] **When you don't know** - Say "I don't understand X" and research more

**✅ Success criteria:** Hypothesis confirmed or new hypothesis formed

### Phase 4: Implementation

- [ ] **Create failing test case** - Simplest possible reproduction
- [ ] **Implement single fix** - Address root cause, ONE change at a time
- [ ] **Verify fix** - Test passes? No other tests broken?
- [ ] **If fix doesn't work** - Count attempts. If ≥ 3, STOP and question architecture

**✅ Success criteria:** Bug resolved, tests pass, no regressions

## Red Flags - STOP and Return to Phase 1

If you catch yourself thinking:

- ❌ "Quick fix for now, investigate later"
- ❌ "Just try changing X and see if it works"
- ❌ "Add multiple changes, run tests"
- ❌ "Skip the test, I'll manually verify"
- ❌ "It's probably X, let me fix that"
- ❌ "I don't fully understand but this might work"
- ❌ "One more fix attempt" (when already tried 2+)

**ALL of these mean: STOP. Return to Phase 1.**

## After 3 Failed Fixes: Question Architecture

**Pattern indicating architectural problem:**

- Each fix reveals new problem in different place
- Fixes require "massive refactoring" to implement
- Each fix creates new symptoms elsewhere

**STOP and question fundamentals:**

- Is this pattern fundamentally sound?
- Are we "sticking with it through sheer inertia"?
- Should we refactor architecture vs. continue fixing symptoms?

**Discuss with your human partner before attempting more fixes.**

This is NOT a failed hypothesis - this is a wrong architecture.

## Common Rationalizations (Don't Fall For These)

| Excuse | Reality |
|--------|---------|
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "I see the problem, let me fix it" | Seeing symptoms ≠ understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question pattern, don't fix again. |

## Multi-Component Systems

When system has multiple components (CI → build → signing, API → service → database):

**BEFORE proposing fixes, add diagnostic instrumentation:**

```
For EACH component boundary:
  - Log what data enters component
  - Log what data exits component
  - Verify environment/config propagation
  - Check state at each layer

Run once to gather evidence showing WHERE it breaks
THEN analyze evidence to identify failing component
THEN investigate that specific component
```

## Quick Decision Tree

```
Encountered a bug?
  ↓
Have you completed Phase 1 (Root Cause Investigation)?
  ├─ No → GO TO PHASE 1 (do not pass go, do not propose fixes)
  └─ Yes → Continue
        ↓
Have you completed Phase 2 (Pattern Analysis)?
  ├─ No → GO TO PHASE 2
  └─ Yes → Continue
        ↓
Have you completed Phase 3 (Hypothesis and Testing)?
  ├─ No → GO TO PHASE 3
  └─ Yes → Continue
        ↓
Is this your first fix attempt?
  ├─ Yes → GO TO PHASE 4
  └─ No → How many fixes have you tried?
        ├─ 1-2 → Return to Phase 1 with new information
        └─ 3+ → STOP. Question architecture. Discuss with human.
```

## Real-World Impact

**Systematic approach:**
- Time to fix: 15-30 minutes
- First-time fix rate: 95%
- New bugs introduced: Near zero

**Random fixes approach:**
- Time to fix: 2-3 hours of thrashing
- First-time fix rate: 40%
- New bugs introduced: Common

## When to Use

Use for ANY technical issue:

- ✅ Test failures
- ✅ Bugs in production
- ✅ Unexpected behavior
- ✅ Performance problems
- ✅ Build failures
- ✅ Integration issues

**Use this ESPECIALLY when:**

- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

## Supporting Techniques

Available in `/home/ubuntu/skills/systematic-debugging/`:

- **`root-cause-tracing.md`** - Trace bugs backward through call stack
- **`defense-in-depth.md`** - Add validation at multiple layers
- **`condition-based-waiting.md`** - Replace arbitrary timeouts with condition polling

## Related Skills

- **superpowers:test-driven-development** - For creating failing test case (Phase 4, Step 1)
- **superpowers:verification-before-completion** - Verify fix worked before claiming success

---

**Remember:** The skill saves time by preventing wasted effort on wrong fixes. Use it every time.

Print this card and keep it visible while debugging!
