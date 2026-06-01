# 阶段 7：用户注册与登录

## 已完成

### 1. 后端认证（JWT + bcrypt）

| 接口 | 说明 |
|------|------|
| `POST /api/v1/auth/register` | 注册，返回 `access_token` + `user` |
| `POST /api/v1/auth/login` | 登录 |
| `GET /api/v1/auth/me` | 需 Bearer Token，返回当前用户 |

- 用户数据：PostgreSQL `users` 表；数据库不可用时回退 `backend/app/data/users.json`
- 订单接口（创建 / 列表 / 详情 / 支付）**均需登录**，订单关联 `user_id`
- 历史匿名订单：若邮箱与当前用户一致，仍可在「我的订单」中看到

### 2. 账号体系（无邮箱）

- 使用 **账号（username）** 注册/登录，字母数字下划线，3–32 位
- 用户写入 PostgreSQL `users` 表；**同一账号密码下次登录仍有效**（需 Postgres 已启动，`/health` 显示 `database: postgresql`）
- 数据库不可用时回退 `users.json`（重启后数据仍在文件里）

### 3. 密码相关接口

| 接口 | 说明 |
|------|------|
| `POST /api/v1/auth/forgot-password` | 申请重置（演示环境返回 `reset_token`） |
| `POST /api/v1/auth/reset-password` | 凭令牌设置新密码（需 `confirm_password`） |
| `POST /api/v1/auth/change-password` | 登录后修改密码（需当前密码 + 确认新密码） |

注册请求体需包含 `confirm_password`，与 `password` 一致。

### 4. 前端

- `/login`、`/register` — 账号 + 密码登录 / 注册（含确认密码）
- `/forgot-password`、`/reset-password` — 忘记 / 重置密码
- `/account/password` — 登录后修改密码
- 顶栏：未登录显示「登录 / 注册」；已登录显示昵称、「我的订单」、「退出」
- Token 存于 `localStorage`（`gpu_access_token`）
- `/checkout`、`/orders/*` — 未登录自动跳转登录，支持 `?redirect=` 回跳
- 结账表单自动填充当前用户的昵称与邮箱

### 5. 配置

在 `backend/.env` 增加（可参考 `backend/.env.example`）：

```env
JWT_SECRET=请换成足够长的随机字符串
```

Docker Compose 已支持通过根目录 `.env` 传入 `JWT_SECRET`。

## 本地验证

1. 启动 Postgres + 后端 + 前端（与阶段 6 相同）
2. 打开 http://localhost:3000/register 注册账号
3. 选购商品 → 结账 → 下单 → 支付
4. 「我的订单」中应只看到当前用户的订单
5. Swagger：http://localhost:8000/docs → `auth` 分组测试

## 钱包与信誉（阶段 8）

- 玩家：`/wallet` 模拟充值（¥100/500/1000…），余额购买显卡
- 订单流：待支付 → 余额支付 → **已支付待收货** → **确认收货**（款项入商家钱包）
- 信誉分为**隐藏信息**（默认 100，每次成功退款扣 15 分），仅商家可见；退款 Agent 内部参考，不向买家展示具体分数
- 商家后台可查看玩家信誉分、全部订单、**玩家与 AI 的对话记录**

## 商家后台（默认单商家）

- 启动时自动创建商家账号（`MERCHANT_USERNAME` / `MERCHANT_PASSWORD`，默认 `merchant` / `merchant123`）
- 商家入口：http://localhost:3000/merchant/login
- 后台可查看平台全部订单与统计；与用户商城登录分离

## 仍公开（无需登录）

- 商品列表 / 详情
- AI 聊天、智能体、RAG
- `/health`
