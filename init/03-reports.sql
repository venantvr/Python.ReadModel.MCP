-- Directory of BI reports: the database cannot guess who looks at a view, so it is declared.
CREATE SCHEMA bi;
CREATE TABLE bi.report (
  name       text PRIMARY KEY,
  team       text NOT NULL,
  read_model text NOT NULL,
  critical   boolean NOT NULL
);
INSERT INTO bi.report VALUES
  ('Executive dashboard',   'finance',   'read_model.monthly_revenue',     true),
  ('Daily closing',         'finance',   'read_model.daily_revenue',       true),
  ('Website tracking page', 'sales',     'read_model.order_tracking',      true),
  ('Reminder campaign',     'marketing', 'read_model.customers_to_remind', false);
