-- 扩展登录名值域，保留用户主键、外键、角色和账号自增序列。
CREATE TABLE system_user_new (
    user_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT CHECK (user_id > 0),
    username TEXT NOT NULL UNIQUE CHECK (
        instr(username, char(0)) = 0 AND (
            (length(username) BETWEEN 3 AND 32 AND username NOT GLOB '*[^a-z0-9_]*')
            OR (length(username) BETWEEN 2 AND 32 AND username NOT GLOB '*[^一-鿿]*')
        )
    ),
    password_hash TEXT NOT NULL CHECK (length(trim(password_hash)) > 0),
    role TEXT NOT NULL CHECK (role IN ('admin', 'inheritor', 'expert', 'user')),
    inheritor_id INTEGER UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (
        datetime(created_at, '+0 seconds') IS created_at
        AND substr(created_at, 1, 4) <> '0000'
    ),
    CHECK (
        (role = 'inheritor' AND inheritor_id IS NOT NULL)
        OR (role <> 'inheritor' AND inheritor_id IS NULL)
    ),
    FOREIGN KEY (inheritor_id) REFERENCES inheritor (inheritor_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

INSERT INTO system_user_new (user_id, username, password_hash, role, inheritor_id, is_active, created_at)
SELECT user_id, username, password_hash, role, inheritor_id, is_active, created_at FROM system_user;

UPDATE sqlite_sequence
SET seq = max(seq, coalesce((SELECT seq FROM sqlite_sequence WHERE name = 'system_user'), 0))
WHERE name = 'system_user_new';

INSERT INTO sqlite_sequence (name, seq)
SELECT 'system_user_new', seq FROM sqlite_sequence
WHERE name = 'system_user' AND NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = 'system_user_new');

DROP TABLE system_user;
ALTER TABLE system_user_new RENAME TO system_user;

CREATE TRIGGER trg_user_keep_role_binding
BEFORE UPDATE OF role, inheritor_id ON system_user
WHEN NEW.role IS NOT OLD.role OR NEW.inheritor_id IS NOT OLD.inheritor_id
BEGIN
    SELECT RAISE(ABORT, 'user role and inheritor binding cannot be rewritten');
END;
