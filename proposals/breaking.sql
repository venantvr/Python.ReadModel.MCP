-- BREAKING migration: this column feeds the revenue.
ALTER TABLE write_model.orders RENAME COLUMN amount_cents TO total_cents;
