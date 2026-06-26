# Jibao 完整上线流程

适用环境：

- 域名：`jibao.com` / `www.jibao.com`
- VPS IP：`217.154.36.247`
- 系统：AlmaLinux 9
- 当前网站目录：`C:\Users\12568\Documents\Codex\2026-06-10\new-chat\outputs\loopuk-platform-v2`

上线目标分两段：

1. 先让 `https://www.jibao.com` 能稳定打开 Jibao。
2. 上线成功后，再接真实邮件和云端图片存储。

不要把服务器密码、邮箱 SMTP 密码、Cloudflare R2 key 发给别人，也不要发到聊天里。

## 1. IONOS 域名解析

在 IONOS 的 DNS 设置里添加或修改两条 A 记录：

```text
Type: A
Host: @
Value: 217.154.36.247
```

```text
Type: A
Host: www
Value: 217.154.36.247
```

等待几分钟到几小时后，在 Windows PowerShell 测试：

```powershell
nslookup jibao.com
nslookup www.jibao.com
```

如果结果里能看到 `217.154.36.247`，说明域名已经指向 VPS。

## 2. 连接服务器

在 Windows PowerShell 输入：

```powershell
ssh root@217.154.36.247
```

第一次连接会问是否信任服务器，输入：

```text
yes
```

然后输入 VPS 密码。密码输入时屏幕不显示，这是正常的。

## 3. 更新系统并安装基础组件

登录 VPS 后运行：

```bash
dnf update -y
dnf install -y python3 python3-pip python3-virtualenv nginx firewalld unzip rsync
systemctl enable --now firewalld
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --reload
systemctl enable --now nginx
setsebool -P httpd_can_network_connect 1
```

## 4. 创建网站运行目录

后台服务名可以先继续叫 `loopuk`，这只是服务器内部名字；前台网站仍然显示 Jibao。

```bash
useradd --system --home-dir /opt/loopuk --shell /sbin/nologin loopuk || true
mkdir -p /opt/loopuk /etc/loopuk
chown -R loopuk:loopuk /opt/loopuk
```

## 5. 上传网站文件

回到你自己电脑的 Windows PowerShell，不是在 VPS 里面。

```powershell
cd "C:\Users\12568\Documents\Codex\2026-06-10\new-chat\outputs\loopuk-platform-v2"
```

上传代码和部署模板：

```powershell
scp -r app.js index.html platform.css styles.css server.py storage.py mailer.py requirements-cloud.txt README.md deploy root@217.154.36.247:/opt/loopuk/
```

第一次上线建议不要上传本地的 `data` 和 `storage` 文件夹，避免把本地测试账号、测试图片一起带上服务器。服务器会自动创建正式数据库和图片目录。

上传后回到 VPS：

```bash
chown -R loopuk:loopuk /opt/loopuk
```

## 6. 创建 Python 运行环境

在 VPS 里运行：

```bash
cd /opt/loopuk
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
```

当前第一版使用本地 SQLite、本地图片、文件模拟邮件，不需要额外 Python 包。

以后接 Cloudflare R2 图片时再运行：

```bash
.venv/bin/python -m pip install -r requirements-cloud.txt
```

## 7. 配置生产环境变量

```bash
cp /opt/loopuk/deploy/alma9/loopuk.env.example /etc/loopuk/loopuk.env
nano /etc/loopuk/loopuk.env
```

先保持这些配置：

```text
LOOPUK_HOST=127.0.0.1
LOOPUK_PORT=4173
LOOPUK_PUBLIC_BASE_URL=https://www.jibao.com
LOOPUK_MAIL_PROVIDER=file
LOOPUK_REMINDER_INTERVAL_SECONDS=7200
LOOPUK_STORAGE_PROVIDER=local
```

`LOOPUK_MAIL_PROVIDER=file` 的意思是：找回密码、学校认证、未读消息提醒不会真的发邮件，而是先写到服务器的 `data/email-outbox` 里。等网站能打开后再换成真实 SMTP。

## 8. 启动 Jibao 后台服务

```bash
cp /opt/loopuk/deploy/alma9/loopuk.service.example /etc/systemd/system/loopuk.service
systemctl daemon-reload
systemctl enable --now loopuk
systemctl status loopuk
```

如果看到 `active (running)`，说明 Python 网站已经在服务器后台运行。

测试本机访问：

```bash
curl http://127.0.0.1:4173/api/session
```

正常情况下会返回类似：

```json
{"user": null, "unread_messages": 0}
```

## 9. 配置 Nginx 域名入口

```bash
cp /opt/loopuk/deploy/alma9/nginx-jibao.conf.example /etc/nginx/conf.d/jibao.conf
nginx -t
systemctl reload nginx
```

现在用浏览器打开：

```text
http://www.jibao.com
```

如果能看到 Jibao 首页，说明 HTTP 已经上线。

## 10. 配置 HTTPS

确认 `http://www.jibao.com` 能打开后，再做 HTTPS。

```bash
dnf install -y epel-release
dnf install -y certbot python3-certbot-nginx
certbot --nginx -d www.jibao.com -d jibao.com
```

Certbot 会问邮箱和是否同意条款，按提示操作即可。

完成后测试自动续期：

```bash
certbot renew --dry-run
```

然后浏览器打开：

```text
https://www.jibao.com
```

## 11. 上线后必须测试的功能

至少测试这些：

- 首页能打开
- 可以注册账号
- 可以登录和退出
- 可以发布闲置
- 可以上传首页主图
- 可以选择普通出售 / 预售
- 预售可以选择是否需要定金
- 商品详情页能打开
- 评论可以发布
- 收藏可以使用
- 站内聊天可以发送消息
- 个人中心能修改资料
- 找回密码会写入 `data/email-outbox`
- 学校认证邮件会写入 `data/email-outbox`

服务器里可以查看数据和图片是否生成：

```bash
ls -lh /opt/loopuk/data
ls -R /opt/loopuk/storage/objects | head
```

## 12. 常用维护命令

查看网站服务状态：

```bash
systemctl status loopuk
```

查看网站实时日志：

```bash
journalctl -u loopuk -f
```

重启网站：

```bash
systemctl restart loopuk
```

查看 Nginx 状态：

```bash
systemctl status nginx
```

检查 Nginx 配置：

```bash
nginx -t
```

## 13. 以后更新代码

在你电脑上：

```powershell
cd "C:\Users\12568\Documents\Codex\2026-06-10\new-chat\outputs\loopuk-platform-v2"
scp -r app.js index.html platform.css styles.css server.py storage.py mailer.py requirements-cloud.txt README.md deploy root@217.154.36.247:/opt/loopuk/
```

在 VPS 上：

```bash
chown -R loopuk:loopuk /opt/loopuk
systemctl restart loopuk
journalctl -u loopuk -n 50 --no-pager
```

更新代码时不要覆盖服务器上的 `data` 和 `storage`，否则可能会覆盖真实用户数据和图片。

## 14. 数据备份

第一阶段至少每天手动备份一次数据库和图片：

```bash
mkdir -p /opt/jibao-backups
cp /opt/loopuk/data/loopuk.db /opt/jibao-backups/loopuk-$(date +%F-%H%M).db
tar -czf /opt/jibao-backups/storage-$(date +%F-%H%M).tar.gz -C /opt/loopuk storage
```

后面可以加自动定时备份。

## 15. 接真实邮件

网站能稳定打开后，再把邮件从 `file` 切到 `smtp`。

你需要先选择邮件服务商，例如 Resend、Mailgun、SendGrid 或 IONOS 自带邮箱 SMTP。

大致需要改 `/etc/loopuk/loopuk.env`：

```text
LOOPUK_MAIL_PROVIDER=smtp
LOOPUK_MAIL_FROM=Jibao <notifications@jibao.com>
LOOPUK_SMTP_HOST=你的SMTP服务器
LOOPUK_SMTP_PORT=465
LOOPUK_SMTP_USERNAME=你的SMTP用户名
LOOPUK_SMTP_PASSWORD=你的SMTP密码或API Key
LOOPUK_SMTP_USE_SSL=true
```

改完后：

```bash
systemctl restart loopuk
```

真实邮件通常还需要在域名 DNS 里添加 SPF、DKIM、DMARC 记录。这个等你选好邮件服务商后再单独配置。

## 16. 接云端图片存储

第一版可以先用 VPS 本地图片：

```text
LOOPUK_STORAGE_PROVIDER=local
```

等访问量上来后再切 Cloudflare R2：

```bash
cd /opt/loopuk
.venv/bin/python -m pip install -r requirements-cloud.txt
nano /etc/loopuk/loopuk.env
```

然后加入：

```text
LOOPUK_STORAGE_PROVIDER=r2
LOOPUK_R2_BUCKET=你的bucket
LOOPUK_R2_ENDPOINT=https://你的account-id.r2.cloudflarestorage.com
LOOPUK_R2_ACCESS_KEY_ID=你的key
LOOPUK_R2_SECRET_ACCESS_KEY=你的secret
LOOPUK_R2_PUBLIC_URL=https://你的图片公开域名
```

改完：

```bash
systemctl restart loopuk
```

注意：切换 R2 后，新上传的图片会进入 R2；旧的本地图片是否迁移，可以后面单独做。

## 17. 常见问题判断

如果 `http://www.jibao.com` 打不开：

- 先查 DNS：`nslookup www.jibao.com`
- 再查防火墙：`firewall-cmd --list-services`
- 再查 Nginx：`systemctl status nginx`

如果出现 502：

- 通常是 Python 服务没运行
- 查：`systemctl status loopuk`
- 查日志：`journalctl -u loopuk -n 100 --no-pager`

如果 HTTPS 申请失败：

- 先确认 HTTP 能打开
- 先确认 DNS 已指向 `217.154.36.247`
- 再重新运行 `certbot --nginx -d www.jibao.com -d jibao.com`

如果图片上传失败：

- Jibao 当前单张图片限制 5MB
- Nginx 配置已经允许 20MB 请求
- 查日志：`journalctl -u loopuk -f`

