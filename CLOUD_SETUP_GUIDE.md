# LoopUK 云图片存储与真实邮件配置

这份指南按当前 LoopUK 代码编写。配置完成后：

- 新上传的商品图和头像会保存到 Cloudflare R2。
- 密码重置、大学邮箱认证、未读消息提醒会通过 Resend SMTP 真正发邮件。
- 后台服务每两小时检查一次新的未读私聊；同一批消息不会重复提醒。用户可以在“我的 → 资料与认证”关闭提醒。

## 一、先准备自己的域名

建议准备一个域名，例如 `loopuk.co.uk`：

- 网站：`https://loopuk.co.uk`
- 图片：`https://images.loopuk.co.uk`
- 发件地址：`notifications@loopuk.co.uk`

不要把 API 密钥写入 `app.js`、HTML 或提交到 Git。

## 二、配置 Cloudflare R2 图片存储

### 1. 创建存储桶

1. 登录 Cloudflare 控制台。
2. 打开 **R2 Object Storage**。
3. 创建名为 `loopuk-images` 的 bucket。
4. 选择 Standard 存储。

### 2. 连接图片域名

1. 进入 `loopuk-images`。
2. 打开 **Settings → Custom Domains → Add**。
3. 输入 `images.loopuk.co.uk`。
4. 等待状态变成 Active。

正式环境应使用自定义域名。`r2.dev` 更适合开发测试。

### 3. 创建最小权限密钥

1. 在 R2 页面选择 **Manage R2 API Tokens**。
2. 创建只允许 `loopuk-images` 的 **Object Read & Write** token。
3. 保存以下内容；Secret Access Key 之后不会再次显示：
   - Account ID
   - Access Key ID
   - Secret Access Key
4. Endpoint 格式是：

```text
https://<ACCOUNT_ID>.r2.cloudflarestorage.com
```

### 4. 安装 R2 所需依赖

在项目目录运行：

```powershell
python -m pip install -r .\requirements-cloud.txt
```

### 5. 设置环境变量

复制 `production-config.example.ps1` 为一个不要提交到 Git 的私密文件，例如：

```powershell
Copy-Item .\production-config.example.ps1 .\production-config.ps1
```

编辑其中的 R2 配置：

```powershell
$env:LOOPUK_STORAGE_PROVIDER = "r2"
$env:LOOPUK_R2_BUCKET = "loopuk-images"
$env:LOOPUK_R2_ENDPOINT = "https://你的_ACCOUNT_ID.r2.cloudflarestorage.com"
$env:LOOPUK_R2_ACCESS_KEY_ID = "你的 Access Key ID"
$env:LOOPUK_R2_SECRET_ACCESS_KEY = "你的 Secret Access Key"
$env:LOOPUK_R2_PUBLIC_URL = "https://images.loopuk.co.uk"
```

启动后，新上传图片会进入 R2。现有本地图片不会自动迁移，迁移前请保留 `storage/objects/`。

## 三、配置真实邮件

当前代码支持标准 SMTP。推荐先使用 Resend，因为配置较简单。

### 1. 创建 Resend 账号并验证域名

1. 注册 Resend。
2. 在 **Domains** 添加你的域名，例如 `loopuk.co.uk`。
3. 按 Resend 提示，把 SPF、DKIM 等 DNS 记录添加到 Cloudflare。
4. 等待域名状态变成 Verified。
5. 创建一个只用于 LoopUK 的 API Key。

### 2. 填写 SMTP 配置

在 `production-config.ps1` 填写：

```powershell
$env:LOOPUK_MAIL_PROVIDER = "smtp"
$env:LOOPUK_MAIL_FROM = "LoopUK <notifications@loopuk.co.uk>"
$env:LOOPUK_SMTP_HOST = "smtp.resend.com"
$env:LOOPUK_SMTP_PORT = "465"
$env:LOOPUK_SMTP_USERNAME = "resend"
$env:LOOPUK_SMTP_PASSWORD = "你的 Resend API Key"
$env:LOOPUK_SMTP_USE_SSL = "true"
$env:LOOPUK_PUBLIC_BASE_URL = "https://loopuk.co.uk"
$env:LOOPUK_REMINDER_INTERVAL_SECONDS = "7200"
```

### 3. 启动并测试

运行配置文件：

```powershell
powershell -ExecutionPolicy Bypass -File .\production-config.ps1
```

测试未读提醒任务：

```powershell
python -c "import server; server.initialise_database(); print(server.run_unread_email_reminders())"
```

邮件发送结果会记录在数据库 `email_delivery_log` 表中。

未配置 SMTP 时，邮件不会丢失，而是写入：

```text
data/email-outbox/
```

## 四、重要运行要求

- 两小时提醒任务依赖 `server.py` 持续运行；关闭电脑或服务后任务不会执行。
- 当前适合单个服务器进程。未来部署多个进程时，应把定时任务迁移到独立 worker 或 cron，避免重复邮件。
- 正式部署应使用 PostgreSQL、HTTPS、备份和进程守护服务。
- 不要把 `production-config.ps1`、SMTP 密钥或 R2 密钥上传到公开仓库。
