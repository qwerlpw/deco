# G2 前台实现报告

实现首页九段、双品类目录与筛选、统一产品详情、搭配、案例、文章、流程、公司、资质、联系、意向清单、搜索、隐私与成功页。28 个模板位于 `templates/catalog/`，价格、卡片、分页、表单与流程复用 includes。所有主要内容使用 SSR；JSON-LD 输出为服务端安全转义的 `application/ld+json`，富文本使用服务端 allowlist 清洗结果。

`design-system/deco/MASTER.md` 记录 G2 视觉与无障碍规则。`frontend/styles.css` 使用 Tailwind 本地编译和响应式样式；系统中文字体、线性 SVG、青雾白与铜金大字价格。正文/雾白对比 13.84:1，次文字 5.03:1；铜金价格白底 3.28:1、雾白 3.07:1，最小 28px/700。

`frontend/islands.js` 使用 Vue 3 局部增强：筛选 URL 同步、Ajax 列表和 popstate；SKU/图集放大；安全 localStorage 清单恢复、增删数量与跨标签同步；抽屉焦点圈定、Escape 和返回焦点；品类推断、尺寸字段、前后端就近错误、CSRF JSON 提交、防连点和成功清空。用户内容不通过 v-html 渲染；仅 catalog API 的服务端 autoescape HTML用于替换筛选列表。原生 GET 筛选与 POST 留资仍可用，电话始终为主入口。

验证结果：

- `node --test frontend/logic.test.js` 首次因逻辑模块尚未实现而失败；实现后 `npm test` 5/5 通过，覆盖损坏恢复、规格去重、数量边界、品类推断、身份 payload、筛选 URL 与手机号/隐私校验。
- `node --check frontend/islands.js` 通过；`@vue/compiler-dom` 对 3 个动态交互模板编译通过。
- Django loader 对 28 个 SSR 模板编译通过；`.venv/bin/python manage.py test catalog --verbosity 1` 21/21 通过。
- `npm run build` 最终通过：`static/catalog/styles.css` 45.56KB（gzip 9.96KB），`static/catalog/islands.js` 196.23KB（gzip 73.26KB）。
- 依赖联网安装在沙箱内无响应后按权限规则重试；最终安装和构建成功，未修改系统配置。

浏览器 375/768/1440px、抽屉键盘与完整留资链路由主代理统一联调，本报告不声称这些项目已验收。真实 4G LCP、Safari/微信两版兼容仍需上线前设备验证。演示照片是主代理准备的 Unsplash 图库素材，并非 AI 生成，上线前应替换为真实产品/项目照片。真实电话、二维码、备案和资质待运营配置；未配置时明确展示空态，不生成虚构号码或证书。

## 审查收口（2026-12-15）

已修复 `docs/frontend-review.md` 两项 P2：抽屉接收后台微信二维码，条件展示 96px 图片与可访问说明，未配置时展示明确空态；清单读写失败独立于提醒次数，一次通知后在抽屉及清单页持续展示“仅本页暂存，刷新/离开后会丢失”。确有未保存作品时触发浏览器离开保护，不影响正常持久化。

新增 3 项 Node 回归测试，先观察 storage export 缺失失败，再观察抽屉未渲染二维码失败，修复后 `npm test` 8/8 通过。测试使用拒绝读写/配额不足的存储模拟，以及真实 Vue SSR 抽屉渲染，覆盖二维码 96px、alt、空态与存储告警。

一并接入首页和流程页共享 `site.process_title/process_description`，尺寸与服务城市通过 join 展示，公司页使用可上传厂房图，联系页在配置时呈现响应式地图 iframe（title/lazy/referrerpolicy）并保留地图外链。Hero 首图、alt、srcset、预加载均使用同一服务端配置；品类卡使用已上传分类图。可选 Hero 图集提供手动上一/下一、缩略选择与 live 状态播报，无自动播放。桌面移动菜单按钮已隐藏，移动端仍可用；已有 Look 色样字段保留。

最终验证：Django `catalog` 37/37、28 个 SSR 模板编译通过；4 个 Vue 模板（含手动 Hero）编译通过；一次性 SSR 配置检查证明 Hero/preload 来源一致、分类图生效、流程文案共用、列表不显示 Python 表达式、地图 iframe 与外链共存。`npm run build` 成功，CSS 46.62KB（gzip 10.16KB）、JS 198.39KB（gzip 73.92KB）。主代理继续最终浏览器验收与 graphify 更新。
