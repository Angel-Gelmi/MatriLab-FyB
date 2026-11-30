"""Vencimiento atómico de carritos y sus reservas."""


def expire(conn, instant, enrollment_end):
    owns_transaction=not conn.in_transaction
    if owns_transaction: conn.execute('BEGIN IMMEDIATE')
    try:
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='import_reviews'").fetchone():
            conn.execute('DELETE FROM import_reviews WHERE expires<=?',(instant,))
        params=(instant,enrollment_end,enrollment_end,instant)
        conn.execute("UPDATE selections SET status='expired' WHERE status='reserved' AND cart_id IN (SELECT id FROM carts WHERE status='open' AND (expires<=? OR ? IS NULL OR ?<=?))",params)
        conn.execute("UPDATE carts SET status='expired' WHERE status='open' AND (expires<=? OR ? IS NULL OR ?<=?)",params)
        if owns_transaction: conn.commit()
    except BaseException:
        if owns_transaction: conn.rollback()
        raise
