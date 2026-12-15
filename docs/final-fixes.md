# DECO 最终审查修复记录

本次修复覆盖 `docs/final-review.md` 的四项 P2。未提交、推送或合并；没有修改开发数据库、演示素材、样式或需求说明书。

## 四项修复状态

| 问题 | 修复 | 回归证据 |
| --- | --- | --- |
| SQLite 同号并发失败 | `deco/settings.py` 配置 SQLite `transaction_mode=IMMEDIATE`，保留 20 秒 timeout；原有合并服务与限流不变。 | 独立临时文件数据库、双线程真实 API 请求，首次同号提交 10 轮均为 HTTP 200/201、单行、`duplicate_count=1`；已有询盘并发合并 10 轮均为 HTTP 200/200、单行、`duplicate_count=2`。 |
| 公开案例/文章泄露草稿关联 | 关联产品使用 `Prefetch` 与现有 `products_query()`；文章关联 Look 使用现有 `published_looks()`。模板保留 `.all` 接口，读取过滤后的缓存。 | 已发布产品/Look 仍显示；草稿产品、草稿 Look、含未发布子产品的 Look 的名称、价格及链接不公开。草稿产品详情仍为 404。 |
| 询盘默认保存绕过状态 CAS | `InquiryAdmin.changeform_view` 拒绝标准 POST（403），GET 隐藏标准保存控件；状态按钮继续走原有权限检查与 CAS，删除仍走原有权限。 | 真实销售与超级管理员客户端标准 POST，模拟 `get_object` 持有旧 contacted 对象，数据库 won 与更新后的重复计数不被覆盖；保存按钮不显示。既有状态机、伪造状态、陈旧 transition 与管理员隐私删除确认回归继续通过。 |
| 留资 CTA 配置未生效 | 共用表单提交按钮读取 `site.inquiry_cta`，空值保留原默认文案。 | 首页、联系页、清单页均显示新配置的提交按钮文案；异步提交现有代码保存并恢复按钮原始 HTML，因此恢复时保留配置文案和图标。 |

## SQLite 策略与复现方式

本地依赖为 Django 6.0.11，其 SQLite backend 原生支持 `IMMEDIATE` 并在外层 `atomic()` 开始时执行 `BEGIN IMMEDIATE`。这让写事务在读取合并对象之前获取数据库写锁，第二个请求等待首个事务提交后读取最新记录，避免 DEFERRED 事务先读后竞争升级写锁。无需增加依赖、进程全局锁或吞掉数据库错误，也不会再次消耗限流次数。

新增 `scripts/check_inquiry_concurrency.py` 是可重复的独立自检：在 Django 建立连接前将数据库路径指向 `TemporaryDirectory` 中的新 SQLite 文件，迁移后进行双线程 API 请求；每个线程持有自己的连接。Barrier 位于请求/事务开始之前，首次真实询盘 SELECT 后仅短暂停顿 50ms 放大竞争，没有事务内 Barrier，也没有替换锁或数据库结果。全部连接关闭后清理临时文件，不访问项目 `db.sqlite3`。它独立于 Django 默认 shared-memory `TestCase`，避免测试外层事务与线程连接影响结论。

修复前，新自检在首次同号创建时复现 `OperationalError: database is locked`；新增五项 Django 回归在公开关联、CTA、保存控件及标准 POST 处均失败（含子测试共十次断言失败）。修复后均通过。Admin 陈旧对象场景明确属于模拟陈旧读取，不宣称它是无模拟的实际 HTTP 并发。

## 验证命令与结果

- `.venv/bin/python scripts/check_inquiry_concurrency.py`：20 轮、40 次并发请求全部成功，数据库记录数与重复计数全部正确；临时数据库清理成功。
- `.venv/bin/python manage.py test --verbosity 1`：43/43 通过，测试数据库已销毁。
- `.venv/bin/python manage.py check`：零问题。
- `npm test`：8/8 通过。
- `git diff --check`：通过。

## 边界与风险

`IMMEDIATE` 会让所有显式 SQLite 事务提前争用写锁，可能降低长事务的并发吞吐；一期短事务和单 worker 多线程部署适用。若其他写事务持续超过现有 20 秒 timeout，SQLite 仍可能报锁等待超时；本次验证覆盖已确认的同号读写升级竞争，不代表生产负载压测。未来写入规模增长时按既定规划迁移 PostgreSQL。

本次没有重做生产构建、线上部署、浏览器兼容或性能测试；无需重建前端 bundle 的模板变更由 Django 运行时渲染。图谱更新由根代理统一执行，独立 scoped 复审由根代理安排。
