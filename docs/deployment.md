# 部署与备份

生产机部署前确认域名与 ICP 备案已完成，并替换演示产品、案例、文章、联系方式与图片。SQLite 适用于一期单机部署；后端端口只监听回环地址，外部流量经 Nginx HTTPS 进入。

## 环境配置

安装 `requirements.txt` 中的依赖，在项目目录执行迁移、种子和静态收集。管理员通过 `createsuperuser` 创建，不使用共享演示账号。

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY='由部署密钥管理器提供的随机高强度密钥'
export DJANGO_ALLOWED_HOSTS='www.example.com'
export DJANGO_TRUSTED_PROXY_IPS='127.0.0.1'
export DJANGO_BEHIND_PROXY=1
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py collectstatic --noinput
```

`DEBUG=0` 时 Django 会强制设置 HTTPS 跳转、Secure session/CSRF cookie 和 HSTS。把 `DJANGO_SECRET_KEY` 放在服务管理器或密钥管理器中，勿写入代码或提交到仓库。媒体目录 `media/` 必须持久化并限制为应用用户可读写，静态目录由 Web 服务器只读提供。

## Gunicorn 与 Nginx

使用单 worker 和四线程运行；当前 `LocMemCache` 限流计数只在单进程内共享，不能在多 worker 间保持一致。若要扩展到多个 worker、主机或容器，先将缓存换为共享后端并验证原子计数。

```bash
.venv/bin/gunicorn deco.wsgi:application \
  --bind 127.0.0.1:8000 \
  --workers 1 \
  --threads 4 \
  --access-logfile -
```

Nginx 负责 TLS 证书与 HTTPS 跳转，反代配置至少传递以下请求头。Django 只在 `REMOTE_ADDR` 属于 `DJANGO_TRUSTED_PROXY_IPS` 时采信 `X-Real-IP`；Nginx 与 Gunicorn 应运行在同一台主机，且 Gunicorn 只绑定 `127.0.0.1`。

```nginx
client_max_body_size 32m;
gzip on;
gzip_vary on;
gzip_types text/css application/javascript application/json image/svg+xml;

location /static/ {
    alias /opt/deco/staticfiles/;
}

location /media/ {
    alias /opt/deco/media/;
}

location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

仅信任来自本机 Nginx 的代理头。不要把 Gunicorn 绑定到公网网卡，也不要把非可信网络加入 `DJANGO_TRUSTED_PROXY_IPS`。`X-Forwarded-Proto` 只在 `DJANGO_BEHIND_PROXY=1` 时用于 Django 的 HTTPS 判断。

## 每日备份与恢复

通过系统定时器每天运行 `backup_db`。命令使用 SQLite 在线备份 API，可在站点运行时创建一致快照；目标固定为项目 `backups/` 子目录，文件权限为 0600，并清理超过 30 天、且文件名符合本命令格式的旧数据库备份。

```cron
0 2 * * * cd /opt/deco && .venv/bin/python manage.py backup_db
```

命令只备份数据库。上传图片在 `media/`，需另行归档到独立磁盘或对象存储，并为媒体备份设置 30 天保留策略。例如：

```cron
5 2 * * * tar -czf /srv/backups/deco-media-$(date +\%F).tar.gz -C /opt/deco media
10 2 * * * find /srv/backups -maxdepth 1 -type f -name 'deco-media-*.tar.gz' -mtime +30 -delete
```

数据库与媒体备份应至少有一份存放在应用主机之外，并定期演练恢复。恢复数据库时先停止写入，再将选定快照恢复到 `DATABASES["default"]["NAME"]` 指定位置；媒体恢复到配置的 `MEDIA_ROOT`。快照可能包含姓名、电话、城市与询盘备注，备份介质和导出文件均应限制访问。

## 上线前确认

- 在正式域名启用 HTTPS，检查 `DJANGO_ALLOWED_HOSTS`、代理 HTTPS 跳转与 Secure cookies。
- 销售每日约 10:30 / 15:30 处理 `new` 询盘；一期不发实时外部通知。
- 确认地毯口径：“本地含铺装，异地服务与费用另议”；货源与工艺保持中性描述，避免未经确认的承诺。
- 替换演示产品和虚构示例案例；只上传已获授权的项目图片，不伪造资质证书或微信二维码。
- 核对 Excel 导出的 PII 保存范围，并检查每天的数据库、媒体备份和恢复流程。
- 执行 `manage.py check --deploy`，并在生产配置下完成 HTTPS 页面和询盘链路检查。
