-- The agent's account sees the STRUCTURE, never the customers' data.
-- "Read only" is not enough: whatever is read is sent to an LLM.
CREATE ROLE agent_ro LOGIN PASSWORD 'ro_pass' CONNECTION LIMIT 3;
ALTER ROLE agent_ro SET default_transaction_read_only = on; -- a guard rail the account can lift by itself
ALTER ROLE agent_ro SET statement_timeout = '3s';

-- The real lock: nothing but the rights below.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA write_model, read_model, bi TO agent_ro;
GRANT SELECT ON bi.report TO agent_ro;
-- Left out on purpose: GRANT SELECT ON write_model.* or read_model.*
