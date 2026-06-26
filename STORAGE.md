# LoopUK 图片存储

图片不应存进 SQLite 数据库，也不应长期依赖服务器单层 `uploads/` 目录。

当前版本通过 `storage.py` 提供统一对象存储接口，开发环境默认写入：

```text
storage/objects/{用途}/{年}/{月}/{随机文件名}
```

例如：

```text
storage/objects/avatars/2026/06/abc.png
storage/objects/products/2026/06/xyz.webp
```

数据库只保存公开 URL，例如 `/media/avatars/2026/06/abc.png`。

正式上线时，建议实现新的 `ObjectStorage` 适配器并接入 Cloudflare R2、
Amazon S3 或 Supabase Storage。这样可以获得 CDN、备份、扩容和访问权限控制，
同时无需修改用户、商品或发布流程。
