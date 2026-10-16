"""Offline account bootstrap and verified SQLite backup / restore."""
import argparse
import getpass
import os
from pathlib import Path
import sqlite3
from app.core import db_context, initialize, transaction, password_hash, new_id

def main():
    p=argparse.ArgumentParser(description='应急案例教研运维工具（请在停止服务后恢复）')
    p.add_argument('--db',default='data/teaching.sqlite3')
    sub=p.add_subparsers(dest='command',required=True)
    add=sub.add_parser('create-admin');add.add_argument('--username',required=True);add.add_argument('--name',default='系统管理员')
    backup=sub.add_parser('backup');backup.add_argument('destination')
    restore=sub.add_parser('restore');restore.add_argument('source')
    args=p.parse_args();target=Path(args.db)
    if args.command=='restore':
        if target.exists():p.error('恢复目标已经存在，请改用新的 --db 路径，核验后再切换服务配置')
        source=Path(args.source).resolve()
        if not source.is_file():p.error('备份文件不存在')
        with sqlite3.connect(f'file:{source}?mode=ro',uri=True) as c:
            if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':p.error('备份完整性检查失败')
            if not {'users','docs','schema_version'}<={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}:p.error('不是本系统的备份文件')
            target.parent.mkdir(parents=True,exist_ok=True)
            with sqlite3.connect(target) as out:
                c.backup(out);out.execute('PRAGMA journal_mode=DELETE');out.execute('DELETE FROM sessions');out.execute('DELETE FROM requests');out.commit()
        print(f'已恢复到新数据库：{target}；请以 DEMO_SEED=0 TEACHING_DB 指定此文件启动并核验')
        return
    if args.command=='backup':
        if not target.is_file():p.error('数据库不存在')
        dest=Path(args.destination)
        if dest.exists():p.error('备份目标已存在，拒绝覆盖')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(f'file:{target.resolve()}?mode=ro',uri=True) as c,sqlite3.connect(dest) as out:
            c.backup(out);out.execute('PRAGMA journal_mode=DELETE');out.execute('DELETE FROM sessions');out.execute('DELETE FROM requests');out.commit()
            if out.execute('PRAGMA integrity_check').fetchone()[0]!='ok':p.error('备份校验失败')
        print(f'备份完整性检查通过：{dest}')
        return
    password=getpass.getpass('管理员密码（至少12位）：')
    if len(password)<12 or password!=getpass.getpass('再次输入：'):p.error('密码不足12位或两次不一致')
    initialize(target);ctx=db_context.set(str(target))
    try:
        with transaction() as c:
            if c.execute('SELECT 1 FROM users WHERE username=?',(args.username,)).fetchone():p.error('账号已存在')
            c.execute('INSERT INTO users(id,username,name,role,password_hash) VALUES(?,?,?,?,?)',
                      (new_id('u'),args.username,args.name,'admin',password_hash(password)))
        print('管理员已建立。正式使用时设置 DEMO_SEED=0。')
    finally:db_context.reset(ctx)

if __name__=='__main__':main()
