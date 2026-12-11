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

Python 3.11 / FastAPI 提供 API，PostgreSQL 16 负责回执事务和持久队列，Redis 记录 worker 心跳，Nginx 提供 API 网关。领域代码在 `backend/domain`，数据库约束在 `backend/migrations`。角色枚举在 `001_core.sql` 与路由依赖中。轮次状态写在 `020_rounds.sql` 和 `rounds.py`，配对计算更新写在 `tasks.py`。许可证见 LICENSE。

本地直接开发时可用 Compose 启动 db 和 redis。配置各自的连接地址后，在 backend 安装 requirements 并分别运行 `uvicorn main:app` 和 `python -m core.queue_worker`。
