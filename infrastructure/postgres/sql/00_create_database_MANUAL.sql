-- OPTIONAL: use ONLY when using an existing local PostgreSQL server (pgAdmin).
-- Connect to the default "postgres" database, NOT to "wildnote".
-- Run this statement once, OUTSIDE a transaction. If wildnote already exists, skip it.
CREATE DATABASE wildnote WITH ENCODING 'UTF8' TEMPLATE template0;
