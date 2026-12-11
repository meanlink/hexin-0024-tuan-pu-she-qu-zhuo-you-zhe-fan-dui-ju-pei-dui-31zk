# 团谱 · 社区桌游折返对局配对

榆桥桌游协会在活动室摆两到六张桌，每轮登记一对一桌游的胜方。值班人原来在表格中手工翻找对手和输赢，偶尔让同一对玩家重复交手。缺回执的轮次会提前结束，换班后也难以找出一份确定的桌次表。团谱把登记名单、桌号和胜负回执衔接起来，给下一班留一份已经锁定的安排。

## 启动

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -s http://localhost:18373/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关为 `http://localhost:18373`，直连 API 为 `http://localhost:19373`，数据库仅绑定本地的 17873。使用 `GET /openapi.json` 查看完整请求参数。通过 `POST /auth/login` 提交 JSON 用户名和密码，拿到 JWT 后在请求头发送 `Authorization: Bearer <access_token>`。

| 演示账户 | 密码 | 职责 |
|---|---|---|
| admin | admin-hexin-demo | 开设或结清赛季，兼有值班权限 |
| operator | operator-hexin-demo | 管理选手、生成并锁桌、登记胜方、结轮 |
| viewer | viewer-hexin-demo | 查选手名单、桌号与实力分 |

`DB_PASSWORD` 与 `JWT_SECRET` 是本地演示设置，可在 `.env` 中调整。设置 `SEED_DEMO=false` 时保留迁移并跳过演示数据。清理演示栈用 `docker compose down -v --remove-orphans`。

## 冬日新手赛

1. 18:40 查 `GET /seasons/DONG-01/entrants`，查看阿文、北桥、晨海、朵云四人。
2. 18:55 值班员用 `POST /seasons/DONG-01/rounds` 请求排双桌。
3. 等 `GET /jobs/{job_id}` 完成，到 `GET /seasons/DONG-01/rounds/1` 检查桌号。
4. 19:00 用 `POST /seasons/DONG-01/rounds/1/lock` 锁桌。当天仍可在两轮之间登记退赛。
5. 对两个桌号各提交 `POST /seasons/DONG-01/rounds/1/boards/{board}/winner`，请求体为 `{"winner":"阿文"}` 一类的当桌选手。
6. 19:20 用 `POST /seasons/DONG-01/rounds/1/finish` 结轮，然后查 `/seasons/DONG-01/leaderboard`。
7. 继续两轮。第四轮若已用尽六种组合，调度返回明确的拒绝原因，由值班员撤掉拒绝草案后管理员结赛季。

## 实力与排桌

已结轮次的回执进入 Bradley–Terry 模型。以双方实力差经 sigmoid 得到主方胜率，拟合对数损失并加 L2 正则，初始实力统一为零。排桌在可用桌数内枚举可行完整配对，最小化实力差绝对值之和，选手游戏偏好不同时加 0.15。已有对手组合为硬约束。枚举规模受最多 12 人限制，相同代价以昵称顺序确定结果。

## 开局先手与锁桌

桌单上每桌两位选手的对手组合与桌号由排桌草案固定，锁桌只确定“名字写在前头、先走”的开局者，不挪桌、不换对手。`pairings.home/away` 始终按昵称 C 序保存规范座位，真正的开局者写入 `pairings.first_player`，并随 `GET /seasons/{code}/rounds/{number}` 的每桌返回（`first` 为同值别名）。报名次序在 `entrants.reg_seq` 中按报名事务记录，`GET /seasons/{code}/entrants` 一并返回。

- **首场（赛季尚无已结桌单）**：锁桌时对每桌做公平分配。每赛季六桌采用配额化随机：无论同桌比较的是报名先后还是昵称先后，两类“靠前的人先走”的桌数在该赛季都贴近三桌；跨 100 个赛季合计 600 桌时，两个计数都稳定落在 240–360 之间。具体偏向哪几桌由随机洗牌决定，先手结果不可由报名顺序或昵称预测。
- **往后轮次**：锁桌事务按轮读取本赛季已结桌单（复用桌单查询读取），对每桌两人统计整季先手次数与最近连续当后手的长度，按固定优先级判先手：整季先走次数更少者优先；次数相同则最近连续当后手更久者优先；仍相同按昵称顺序兜底。规则是纯函数，同样的经历得到同样的待遇。
- **并发与重试**：锁桌在赛季行锁与轮次行锁内一次性完成“判先手 + 写 `first_player` + 置 `locked`”。两名值班员并发锁同一轮时串行化，只有第一次锁定生成先手；对已锁定轮次重复 `POST .../lock` 直接幂等返回原桌单，因此中断重试或多人同时提交后，按轮查到的先手与第一次锁定完全一致。

Python 3.11 / FastAPI 提供 API，PostgreSQL 16 负责回执事务和持久队列，Redis 记录 worker 心跳，Nginx 提供 API 网关。领域代码在 `backend/domain`，数据库约束在 `backend/migrations`。角色枚举在 `001_core.sql` 与路由依赖中。轮次状态写在 `020_rounds.sql` 和 `rounds.py`，配对计算更新写在 `tasks.py`，开局判定写在 `opening.py` 与 `050_opening.sql`。许可证见 LICENSE。

本地直接开发时可用 Compose 启动 db 和 redis。配置各自的连接地址后，在 backend 安装 requirements 并分别运行 `uvicorn main:app` 和 `python -m core.queue_worker`。
