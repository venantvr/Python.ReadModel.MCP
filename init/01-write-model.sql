-- WRITE model: where the aggregates are saved.
CREATE SCHEMA write_model;

CREATE TABLE write_model.orders (
  number         text PRIMARY KEY,
  customer_email text NOT NULL,
  status         text NOT NULL,
  amount_cents   bigint NOT NULL,
  placed_on      date NOT NULL
);
CREATE TABLE write_model.payments (
  order_number text REFERENCES write_model.orders,
  accepted     boolean NOT NULL,
  received_on  date NOT NULL
);
CREATE TABLE write_model.parcels (
  order_number text REFERENCES write_model.orders,
  tracking     text NOT NULL,
  shipped_on   date
);

INSERT INTO write_model.orders VALUES
  ('O-1', 'ada@example.org',    'shipped',  4990, '2026-01-10'),
  ('O-2', 'blaise@example.org', 'paid',    12900, '2026-01-10'),
  ('O-3', 'clara@example.org',  'pending',  2500, '2026-01-11');
INSERT INTO write_model.payments VALUES ('O-1', true, '2026-01-10'), ('O-2', true, '2026-01-10');
INSERT INTO write_model.parcels VALUES ('O-1', 'TRACK-001', '2026-01-11');
