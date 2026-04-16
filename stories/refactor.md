# User Story: Refactor Legacy Shopping Cart

As a frontend developer, I want to refactor the legacy shopping cart module so that it is maintainable, testable, and follows modern JavaScript practices.

## Context

The file to refactor is located at: `examples/legacy-cart.js`

Read the file before producing your analysis. You must understand the existing code — its structure, responsibilities, data flow, and all the problems present — before writing anything.

## Acceptance Criteria

- Replace `var` with `const`/`let` throughout
- Replace the global mutable state (`ITEMS`, `total`, `disc`, `usr`, `logged`) with a proper encapsulated module or class
- Replace the XMLHttpRequest in `checkout()` with `fetch` and async/await
- Replace the deeply nested `if/else` chain in `applyCode()` with a lookup table or `Map`
- Replace the `calcTotal()` discount logic (`if disc == 10 ... if disc == 20`) with a formula
- Separate DOM manipulation (`updateUI`) from business logic
- Use descriptive names: `n` → `name`, `p` → `price`, `q` → `quantity`, `t` → `subtotal`, `disc` → `discountPercent`, etc.
- All public functions must preserve their existing behavior (no breaking changes)
