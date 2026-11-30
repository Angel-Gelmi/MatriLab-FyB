import pytest
import app as mod
from matrilab.db.seed import seed_demo


def test_demo_optativa_no_sobrescribe_datos(tmp_path):
    mod.app.config.update(DATABASE=str(tmp_path/'demo.sqlite'))
    with mod.app.app_context():
        mod.init_db(); conn=mod.db()
        seed_demo(conn,'password-test',mod.now())
        assert conn.execute('SELECT count(*) FROM users').fetchone()[0]==2
        assert conn.execute('SELECT count(*) FROM options WHERE published=1').fetchone()[0]==0
        assert conn.execute('SELECT count(*) FROM options').fetchone()[0]==5
        with pytest.raises(ValueError,match='base vacía'): seed_demo(conn,'password-test',mod.now())
        assert conn.execute('SELECT count(*) FROM users').fetchone()[0]==2
