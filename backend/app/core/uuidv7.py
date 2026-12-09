"""UUIDv7 support for servers that do not ship it.

PostgreSQL 19 provides ``uuidv7()`` natively. The sandbox test server is 16, so
this module installs an equivalent plpgsql function there and does nothing on 19.
The column default is ``uuidv7()`` either way, which is what the schema uses.
"""
from __future__ import annotations

import sqlalchemy as sa

SHIM_SQL = """
CREATE OR REPLACE FUNCTION public.uuidv7() RETURNS uuid
LANGUAGE plpgsql VOLATILE AS $$
DECLARE
    unix_ts_ms bytea;
    rand_bytes bytea;
    uuid_bytes bytea;
BEGIN
    unix_ts_ms := substring(int8send((extract(epoch from clock_timestamp()) * 1000)::bigint) from 3);
    rand_bytes := substring(uuid_send(gen_random_uuid()) from 7);
    uuid_bytes := unix_ts_ms || rand_bytes;
    uuid_bytes := set_byte(uuid_bytes, 6, (get_byte(uuid_bytes, 6) & 15) | 112);
    uuid_bytes := set_byte(uuid_bytes, 8, (get_byte(uuid_bytes, 8) & 63) | 128);
    RETURN encode(uuid_bytes, 'hex')::uuid;
END;
$$;
"""


def has_native_uuidv7(conn) -> bool:
    return bool(conn.execute(sa.text("SELECT to_regprocedure('uuidv7()') IS NOT NULL")).scalar())


def ensure_uuidv7(conn) -> bool:
    """Install the shim when the server has no native uuidv7(). Returns True if shimmed."""
    if has_native_uuidv7(conn):
        return False
    conn.execute(sa.text(SHIM_SQL))
    return True
