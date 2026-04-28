# SMS Cat Web - 短信猫管理后台

> 前后端一体化的 SMS Cat 4G模组短信管理 Web 应用

## 功能概览

| 页面 | 功能 | 对接接口 |
|------|------|---------|
| **仪表盘** | 模组状态总览、信号强度、SMS统计、最近消息、快捷操作 | `/api/status`, `/api/sms/list` |
| **发送短信** | 单条发送（中英文）、实时字数统计(70字限制)、模板快捷填充 | `POST /api/sms/send` |
| **消息记录** | 收发列表、搜索过滤、详情弹窗、删除/清空操作 | `/api/sms/list`, `/api/sms/delete/{i}` |
| **批量发送** | 手动输入批量数据、发送间隔配置、逐条发送+重试、结果统计 | `POST /api/sms/send` (循环) |
| **硬件状态** | Bento Grid布局监控：模块/SIM/信号/网络/SMS容量、AT指令日志、自动刷新(10s) | `/api/status` |

## 技术栈

- **前端**: 纯 HTML + Vanilla JS + Tailwind CSS v3 (CDN) + Material Symbols
- **路由**: Hash-based SPA Router（无需构建工具，浏览器直接打开）
- **后端**: FastAPI (Python) - 已有服务 sms_api.py
- **硬件**: M100M-B2 (Y410E) 4G模组 + CH340(COM3)
- **编码方案**: Text模式 + IRA + UCS-2 BigEndian (中文短信唯一可行方案)

## 项目结构

```
sms-cat-web/
├── index.html          # SPA入口（侧边栏+顶栏+路由容器+Toast+Modal）
├── PLAN.md             # 开发计划文档
├── README.md           # 本文件
├── css/
│   └── app.css         # 自定义样式（骨架屏/动画/Toast/Modal等）
└── js/
    ├── utils.js        # 工具函数（中文长度计算/格式化/运营商映射/CSQ解析）
    ├── api.js          # API封装层（统一HTTP请求）
    ├── app.js          # 主应用（路由系统+侧边栏+Toast/Modal组件）
    └── pages/
        ├── dashboard.js   # 仪表盘页
        ├── send-sms.js     # 发送短信页
        ├── messages.js     # 消息记录页
        ├── batch-send.js   # 批量发送页
        └── status.js       # 硬件监控页
```

## 快速启动

### 方式一：分别启动（开发推荐）

```bash
# 1. 启动后端API服务 (端口8000)
python d:\36-workbuddy\sms\sms_api.py

# 2. 启动前端静态服务器 (端口8080)
cd d:\36-workbuddy\sms-cat-web
python -m http.server 8080

# 3. 浏览器访问
# http://localhost:8080
```

### 方式二：直接打开文件

由于使用 CDN 资源，可以直接在浏览器打开 `index.html`。  
但需要确保后端 API 服务已启动且支持跨域（CORS）。

## 设计规范

参考设计稿位于: `d:\36-workbuddy\sms\页面\stitch_sms_modem_manager`

- 主色: **#0057c2** (深蓝)
- 成功色: **#266d00** (绿色)
- 错误色: **#ba1a1a** (红色)
- 字体: Inter (Google Fonts)
- 圆角: 12px (xl)
- 侧边栏: 240px 固定宽度
- 阴影层级: 卡片 `0 2px 8px rgba(0,0,0,0.06)` / 弹窗 `0 4px 12px`
- 布局: Bento Grid (12列栅格)

## 注意事项

- 中文短信单条上限: **70个汉字**（UCS-2编码 = 140字节）
- 超长内容会显示警告但仍可尝试发送
- Status页面支持10秒自动刷新（点击"自动刷新"按钮开启）
- 所有API请求失败会通过全局Toast通知展示错误信息
