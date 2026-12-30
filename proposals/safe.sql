-- SAFE migration: a column is added, no read model uses it yet.
ALTER TABLE write_model.orders ADD COLUMN channel text NOT NULL DEFAULT 'web';
