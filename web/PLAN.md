# SMS Cat Web 前后端一体化项目开发计划

> 创建时间: 2026-04-27  
> 项目目录: `d:\36-workbuddy\sms-cat-web`  
> 后端API: `d:\36-workbuddy\sms\sms_api.py` (FastAPI, 端口 8000)  
> 设计参考: `d:\36-workbuddy\sms\页面\stitch_sms_modem_manager`

---

## 一、项目目标

将已有的 **FastAPI 后端服务** (`sms_api.py`) 和 **企业级前端 UI 设计稿** 整合成一个完整的前后端一体化 **SMS Cat Web 管理后台**。用户可以通过浏览器直接管理短信猫硬件，无需命令行操作。

## 二、技术选型

| 维度 | 方案 | 说明 |
|------|------|------|
| **前端框架** | 纯 HTML + Vanilla JS | 无需构建工具，直接浏览器打开/静态托管 |
| **CSS** | Tailwind CSS v3 (CDN) | 与设计稿一致，原子化样式 |
| **图标** | Material Symbols Outlined (Google Fonts) | 与设计稿一致 |
| **字体** | Inter (Google Fonts) | 与设计稿一致 |
| **路由** | Hash-based SPA Router | 单页面应用，无刷新切换 |
| **后端** | FastAPI (已有) | sms_api.py, 端口8000 |
| **部署** | 静态文件 + API代理 或 FastAPI挂载静态文件 | 一体化启动 |

## 三、项目结构

```
sms-cat-web/
├── PLAN.md                  # 本文档
├── README.md                # 项目说明
├── index.html               # SPA入口 + 侧边栏布局 + 路由容器
├── css/
│   └── app.css              # 自定义样式（覆盖Tailwind）
├── js/
│   ├── app.js               # 主应用：路由系统 + 侧边栏高亮 + 公共逻辑
│   ├── api.js               # API封装：所有HTTP请求统一管理
│   ├── pages/
│   │   ├── dashboard.js     # Dashboard页：状态概览+最近消息
│   │   ├── send-sms.js      # 发送短信页：表单+字数统计
│   │   ├── messages.js      # 消息列表页：列表+筛选+分页
│   │   ├── batch-send.js    # 批量发送页：文件上传+手动输入
│   │   └── status.js        # 硬件监控页：模组/SIM/信号详情
│   └── utils.js             # 工具函数：格式化时间、中文长度计算等
└── assets/                   # 静态资源（可选）
```

## 四、后端 API 接口清单

| 方法 | 路径 | 功能 | 对应页面 |
|------|------|------|---------|
| GET | `/api/status` | 模组状态（SIM/信号/运营商） | Dashboard, Status |
| POST | `/api/sms/send` | 发送单条短信 | Send SMS |
| POST | `/api/sms/batch` | 批量发送短信 | Batch Send |
| GET | `/api/sms/list` | 短信消息列表 | Messages, Dashboard |
| GET | `/api/sms/read/{index}` | 读取单条短信详情 | Messages(弹窗) |
| DELETE | `/api/sms/delete/{index}` | 删除单条短信 | Messages |

## 五、页面功能规划

### 1. Dashboard（仪表盘首页）
- **模块状态卡**: 调用 /api/status 显示连接状态、SIM就绪、运营商、信号强度
- **SMS 统计**: 调用 /api/sms/list 统计总数/已读未读（环形图SVG）
- **最近消息表格**: 最近5条消息，点击跳转 Messages 页
- **快捷操作**: FAB按钮快速发短信

### 2. Send SMS（发送短信）
- **手机号输入**: 带 +86 前缀的输入框
- **内容编辑区**: textarea + 实时字数统计（中文70字限制）
- **元数据面板**: 编码格式(UCS2BE)、分段数、预估费用
- **模板快捷区**: 预设模板一键填充
- **发送按钮**: POST /api/sms/send + Loading态 + 成功/失败Toast

### 3. Messages（消息历史）
- **筛选栏**: All / Received / Sent 切换
- **消息卡片列表**: 从 /api/sms/list 获取数据渲染
- **搜索框**: 本地过滤手机号/内容
- **查看详情**: Modal弹窗显示完整内容 + 元信息
- **删除操作**: DELETE /api/sms/delete/{index} + 确认弹窗
- **分页器**: 前端分页

### 4. Batch Send（批量发送）
- **文件上传区**: 拖拽上传 CSV/文本（前端解析）
- **手动输入区**: textarea，格式 `[手机号],[消息]`
- **配置面板**: 发送间隔设置
- **发送结果表格**: 实时显示每条发送结果（成功/失败）
- **Start 按钮**: 逐条调用 /api/sms/send 或 /api/sms/batch

### 5. Status（硬件监控 - Bento Grid布局）
- **模块连接卡**: 连接状态 + 心跳时间
- **SIM卡卡**: 就绪状态 + IMSI
- **信号强度卡**: CSQ值 + 进度条可视化 + 评级
- **网络注册卡**: 运营商 + 注册状态 + 制式(LTE)
- **SMS容量卡**: 已用/总数 + 柱状图
- **实时日志区**: AT指令交互日志模拟
- **自动刷新**: 每10秒轮询 /api/status

## 六、开发步骤

### Phase 1: 项目骨架 ✅ → 进行中
- [x] 创建项目目录和计划文档
- [ ] 创建公共资源: app.css + api.js + utils.js
- [ ] 创建 SPA 入口: index.html (侧边栏 + 顶栏 + 内容容器)
- [ ] 实现路由系统: hash-based SPA router

### Phase 2: 核心页面实现
- [ ] Dashboard 页面 (dashboard.js)
- [ ] Send SMS 页面 (send-sms.js)
- [ ] Messages 页面 (messages.js)
- [ ] Batch Send 页面 (batch-send.js)
- [ ] Status 页面 (status.js)

### Phase 3: 打磨与集成
- [ ] Toast 通知组件（全局提示）
- [ ] Modal 弹窗组件（确认/详情）
- [ ] Loading 态处理
- [ ] 错误处理与边界情况
- [ ] 全链路测试验证

## 七、设计规范要点（来自 DESIGN.md）

- 主色 Primary: **#0057c2** (深蓝)
- 成功色 Secondary: **#266d00** (绿色)
- 错误色 Error: **#ba1a1a** (红色)
- 背景 Background: **#f9f9f9** (浅灰)
- 卡片圆角: **0.75rem (12px)**
- 侧边栏宽度: **240px**
- 字体: **Inter**, 标题600粗细, 正文400
- 阴影层级: 卡片 `0px 2px 8px rgba(0,0,0,0.06)`, 弹窗 `0px 4px 12px`

## 八、关键交互细节

1. **中文短信70字限制**: 实时统计字符数，超限时红色警告
2. **发送Loading态**: 点击Send后按钮禁用+Spinner，收到响应后恢复
3. **自动刷新Status页**: setInterval 10秒轮询，用户离开页面时停止
4. **Modal关闭方式**: 点击遮罩层/ESC键/关闭按钮
5. **删除确认**: 删除前弹出确认Modal，防止误操作
6. **错误Toast**: 所有API错误通过全局Toast组件显示，3秒后消失
