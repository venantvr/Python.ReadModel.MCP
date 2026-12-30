-- READ models (CQRS): views prepared for screens and reports.
CREATE SCHEMA read_model;

CREATE VIEW read_model.order_tracking AS
  SELECT o.number, o.status, p.tracking, p.shipped_on
  FROM write_model.orders o LEFT JOIN write_model.parcels p ON p.order_number = o.number;
COMMENT ON VIEW read_model.order_tracking IS '"Where is my parcel?" page of the website';

CREATE MATERIALIZED VIEW read_model.daily_revenue AS
  SELECT o.placed_on AS day, sum(o.amount_cents) AS total_cents
  FROM write_model.orders o JOIN write_model.payments p ON p.order_number = o.number AND p.accepted
  GROUP BY o.placed_on;
COMMENT ON MATERIALIZED VIEW read_model.daily_revenue IS 'Revenue collected per day';

-- A view built on another view: the impact cascades.
CREATE VIEW read_model.monthly_revenue AS
  SELECT date_trunc('month', day) AS month, sum(total_cents) AS total_cents
  FROM read_model.daily_revenue GROUP BY 1;
COMMENT ON VIEW read_model.monthly_revenue IS 'Monthly revenue';

CREATE VIEW read_model.customers_to_remind AS
  SELECT customer_email, number FROM write_model.orders WHERE status = 'pending';
COMMENT ON VIEW read_model.customers_to_remind IS 'Confirmed but unpaid orders';
