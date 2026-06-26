# LoopUK 上线步骤：AlmaLinux 9 + www.jibao.com

你现在已经有域名 `www.jibao.com`，还需要一台可以运行 Python 后端的服务器。系统是 AlmaLinux 9，可以部署当前 LoopUK。

不要把服务器密码、邮箱 API key、R2 key 发给别人。下面命令里的敏感内容都应只保存在服务器上。

## 0. 你还需要确认的信息

- 服务器 IPv4 地址
- IONOS 后台是否能用 SSH 登录 root
- DNS 是否可以编辑 `jibao.com` 的记录

## 1. DNS 指向服务器

在 IONOS 的 DNS 设置里添加或修改：

```text
Type: A
Host: @
Value: 你的服务器 IPv4
```

再添加：

```text
Type: A
Host: www
Value: 你的服务器 IPv4
```

等待 DNS 生效。通常几分钟到数小时。

## 2. 第一次连接服务器

在 Windows PowerShell 里：

```powershell
ssh root@你的服务器IPv4
```

第一次会问是否信任服务器，输入：

```text
yes
```

然后输入服务器密码。密码输入时屏幕不显示，这是正常的。

## 3. 安装系统组件

在服务器里运行：

```bash
dnf update -y
dnf install -y python3 python3-pip python3-virtualenv nginx firewalld rsync unzip
systemctl enable --now firewalld
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --reload
systemctl enable --now nginx
```

AlmaLinux 9 默认启用 SELinux。Nginx 需要访问本机 Python 服务，所以运行：

```bash
setsebool -P httpd_can_network_connect 1
```

## 4. 创建运行用户和目录

```bash
useradd --system --home-dir /opt/loopuk --shell /sbin/nologin loopuk
mkdir -p /opt/loopuk /etc/loopuk
chown -R loopuk:loopuk /opt/loopuk
```

## 5. 上传网站文件

在你电脑本地进入项目目录：

```powershell
cd C:\Users\12568\Documents\Codex\2026-06-10\new-chat\outputs\loopuk-platform-v2
```

把文件上传到服务器：

```powershell
scp -r * root@你的服务器IPv4:/opt/loopuk/
```

然后回到服务器里：

```bash
chown -R loopuk:loopuk /opt/loopuk
```

## 6. 创建 Python 虚拟环境

```bash
cd /opt/loopuk
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
```

当前最小上线版本不需要额外 Python 包。之后接 Cloudflare R2 时再安装：

```bash
.venv/bin/python -m pip install -r requirements-cloud.txt
```

## 7. 创建生产环境变量

把模板复制到系统配置目录：

```bash
cp /opt/loopuk/deploy/alma9/loopuk.env.example /etc/loopuk/loopuk.env
```

确认里面有：

```text
LOOPUK_PUBLIC_BASE_URL=https://www.jibao.com
LOOPUK_MAIL_PROVIDER=file
LOOPUK_STORAGE_PROVIDER=local
```

第一阶段先用 file 邮件和本地图片，上线后再接真实邮件和云图片。

## 8. 配置后台服务

```bash
cp /opt/loopuk/deploy/alma9/loopuk.service.example /etc/systemd/system/loopuk.service
systemctl daemon-reload
systemctl enable --now loopuk
systemctl status loopuk
```

如果状态是 `active (running)`，说明 Python 网站已经在后台运行。

本机测试：

```bash
curl http://127.0.0.1:4173/api/session
```

## 9. 配置 Nginx 域名代理

```bash
cp /opt/loopuk/deploy/alma9/nginx-jibao.conf.example /etc/nginx/conf.d/loopuk.conf
nginx -t
systemctl reload nginx
```

现在浏览器访问：

```text
http://www.jibao.com
```

应该能看到网站。

## 10. 配置 HTTPS

等 `http://www.jibao.com` 能打开后，再安装 Certbot：

```bash
dnf install -y epel-release
dnf install -y certbot python3-certbot-nginx
certbot --nginx -d www.jibao.com -d jibao.com
```

证书成功后访问：

```text
https://www.jibao.com
```

## 11. 常用维护命令

查看网站服务状态：

```bash
systemctl status loopuk
```

查看实时日志：

```bash
journalctl -u loopuk -f
```

重启网站：

```bash
systemctl restart loopuk
```

更新代码后：

```bash
chown -R loopuk:loopuk /opt/loopuk
systemctl restart loopuk
```

## 12. 下一阶段

上线成功后按这个顺序继续：

1. 真实邮件：Resend SMTP，用于找回密码、学校认证、未读消息提醒。
2. 云图片：Cloudflare R2，用于商品图和头像。
3. 数据库备份：至少每天备份 `data/loopuk.db`。
4. 安全与合规：隐私政策、用户协议、举报和内容审核。
