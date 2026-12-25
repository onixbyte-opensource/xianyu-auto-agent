# 🚀 Xianyu AutoAgent - 智能闲鱼客服机器人系统

> 本仓库是由 GitHub 用户 [@shaxiu](https://github.com/shaxiu) 开发的 [`XianyuAutoAgent`](https://github.com/shaxiu/XianyuAutoAgent) 改进而来，并添加了一些高级功能。

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/) [![LLM Powered](https://img.shields.io/badge/LLM-powered-FF6F61)](https://platform.openai.com/)

专为闲鱼平台打造的AI值守解决方案，实现闲鱼平台7×24小时自动化值守，支持多专家协同决策、智能议价和上下文感知对话。 


## 🌟 核心特性

### 智能对话引擎
| 功能模块   | 技术实现            | 关键特性                                                     |
| ---------- | ------------------- | ------------------------------------------------------------ |
| 上下文感知 | 会话历史存储        | 轻量级对话记忆管理，完整对话历史作为LLM上下文输入            |
| 专家路由   | LLM prompt+规则路由 | 基于提示工程的意图识别 → 专家Agent动态分发，支持议价/技术/客服多场景切换 |

### 业务功能矩阵
| 模块     | 已实现                        | 规划中                       |
| -------- | ----------------------------- | ---------------------------- |
| 核心引擎 | ✅ LLM自动回复<br>✅ 上下文管理 | 🔄 情感分析增强               |
| 议价系统 | ✅ 阶梯降价策略                | 🔄 市场比价功能               |
| 技术支持 | ✅ 网络搜索整合                | 🔄 RAG知识库增强              |
| 运维监控 | ✅ 基础日志                    | 🔄 钉钉集成<br>🔄  Web管理界面 |

## 🎨效果图
![客服](./images/demo1.png)

<center><em>图1: 客服随叫随到</em></center>

![议价专家](./images/demo2.png)

<center><em>图2: 阶梯式议价</em></center>

![技术专家](./images/demo3.png)

<center><em>图3: 技术专家上场</em></center>

![后台log](./images/log.png) 

<center><em>图4: 后台log</em></center>

## 🚴快速开始
小白请直接查看[保姆级教学文档](https://my.feishu.cn/wiki/JtkBwkI9GiokZikVdyNceEfZncE)
### 环境要求
- Python 3.8+

### 安装步骤

#### 克隆仓库

```shell
git clone https://onixbyte.dev/onixbyte/xianyu-auto-agent.git
cd xianyu-auto-agent
```

#### 安装依赖

```shell
uv sync
```

#### 编辑运行配置

创建一个 `.env` 文件，也可以直接将 `.env.example` 重命名。

```bash
# ===== 大模型配置 =====
# 模型 API Key，默认使用通义千问，通过阿里云百炼模型平台获取
API_KEY=
# 模型 API 地址（OpenAI 兼容接口）
MODEL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
# 模型名称
MODEL_NAME=qwen-max

# ===== 闲鱼账号 =====
# 闲鱼网页端登录后的完整 Cookie 字符串
COOKIES_STR=your_cookies_here

# ===== 行为配置 =====
# 切换自动回复开关的关键词
TOGGLE_KEYWORDS=。
# 是否模拟人工打字延迟：True 开启，False 关闭
SIMULATE_HUMAN_TYPING=False

# ===== 通知配置 =====
# Cookie 异常通知：以下渠道均留空则不启用，可同时配置多个
# 企业微信机器人完整 Webhook 地址
WECOM_BOT_WEBHOOK=
# Bark 设备 Key，留空则不启用 Bark
BARK_KEY=
# Bark 服务地址，默认使用 https://api.day.app 服务器
BARK_SERVER=
# Bark 消息分组，留空则不指定分组
BARK_GROUP=
# Bark 推送加密，留空或 None 表示明文发送
# 取值与 App「推送加密」设置一致：算法 AES128/AES192/AES256 + 模式 CBC/ECB/GCM，填充仅支持 pkcs7
BARK_CRYPT_ALGO=None
# 加密密钥，长度由算法决定：AES128=16、AES192=24、AES256=32 个 ASCII 字符
BARK_CRYPT_KEY=
# 通用 Webhook：以 JSON 发送 title 和 content 字段
GENERIC_WEBHOOK_URL=
# 通知冷却时间（秒），默认 3600；0 表示每次触发都发送
NOTIFY_COOLDOWN_SECONDS=3600
```

通知状态默认保存在 `data/notification_state.json`，容器部署时 `./data` 已挂载，重启后冷却仍然有效。Token 成功刷新后会清除冷却状态，便于下次异常再次提醒。通知请求超时为 10 秒，发送失败只记录日志，不影响原有 Cookie 更新和退出流程。

#### Bark 推送加密

开启后端到端加密，`title`、`body`、`group` 会先序列化为 JSON 再加密，Bark 服务器与苹果 APNs 都只能看到密文。配置分两步，两侧必须完全一致：

1. iPhone 上打开 Bark 首页 → **推送加密** → 加密设置，选择算法 `AES128`、模式 `CBC`、填充 `pkcs7`，并填入密钥。建议随机生成一个 16 位密钥：

```bash
python -c "import secrets,string;print(''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(16)))"
```

2. 在 `.env` 中填写同样的算法与密钥，然后重启程序：

```bash
BARK_CRYPT_ALGO=AES128/CBC/PKCS7
BARK_CRYPT_KEY=上一步生成的密钥
```

`AES192` 对应 24 个字符、`AES256` 对应 32 个字符；密钥必须是 ASCII 字符，中文或 emoji 会导致长度不符。算法名也可写成 `AES128CBC`、`aes-128-cbc` 等形式，`/`、`-` 等分隔符会被忽略。

CBC 与 GCM 每次推送都会生成随机 IV 并随请求一起发送（`iv` 参数），ECB 不发送 IV。密钥与 App 不一致时手机会显示 `Decryption Failed`；算法名错误或密钥长度不符时，Bark 渠道会直接发送失败并记录日志，不会退回明文发送。

如需验证配置，可在项目根目录执行以下命令，向已配置的渠道发送一条测试通知：

```bash
python -c "from dotenv import load_dotenv; load_dotenv(); from requests import Session; from utils.notification import CookieIssueNotifier; CookieIssueNotifier(Session(), cooldown_seconds=0).notify('通知测试', '如果你收到这条消息，说明通知配置正确', '无需处理')"
```

#### 自定义提示词

创建提示词文件 `prompts/*_prompt.txt`（也可以直接将模板名称中的 `_example` 去掉），否则默认读取四个提示词模板中的内容

可以通过编辑 `prompts` 目录下的文件来自定义各个专家的提示词：

- `classify_prompt.txt`: 意图分类提示词
- `price_prompt.txt`: 价格专家提示词
- `tech_prompt.txt`: 技术专家提示词
- `default_prompt.txt`: 默认回复提示词

### 常见问题

#### 离线导入商品信息（解决 RGV587 风控）

若请求商品详情接口时触发 `FAIL_SYS_USER_VALIDATE` / `RGV587_ERROR`，可使用 `tools/` 下的离线解析工具（仅依赖标准库，提供 Python 3 与 Go 两个版本），将商品信息提前写入 `data/chat_history.db`，机器人后续将直接读取本地缓存而不再触发接口风控。

##### 1. 通过浏览器响应导入

在浏览器打开商品详情页，通过 F12 -> Network 找到 `mtop.taobao.idle.pc.detail` 接口，复制其 Response 保存为 `resp.json`：

```bash
# Python 3 版
python3 tools/fetch_item.py --item <商品ID> --from-json resp.json

# Go 版
go run tools/fetch_item.go -item <商品ID> -from-json resp.json
```

##### 2. 通过模板自己编写

先导出最小可用 `itemDO` 模板 `item.json`，手动填写标题（`title`）、描述（`desc`）、价格（`soldPrice`）等字段后，再导入解析：

```bash
# Python 3 版：生成模板 -> 编辑 item.json -> 解析导入
python3 tools/fetch_item.py --item <商品ID> --template --json item.json
python3 tools/fetch_item.py --item <商品ID> --from-json item.json

# Go 版：生成模板 -> 编辑 item.json -> 解析导入
go run tools/fetch_item.go -item <商品ID> -template -json item.json
go run tools/fetch_item.go -item <商品ID> -from-json item.json
```

##### 3. 导出 SQL 或直接写入数据库（可分开使用）

- **导出为 `.sql` 文件**（适合本地生成后上传到服务器执行）：
  
  ```bash
  # Python 3 版 / Go 版均支持导出 SQL
  python3 tools/fetch_item.py --item <商品ID> --from-json resp.json --sql item.sql
  go run tools/fetch_item.go -item <商品ID> -from-json resp.json -sql item.sql
  
  # 在服务器上将 item.sql 写入 data/chat_history.db（无需安装 sqlite3 CLI）
  python3 -c 'import sqlite3; conn = sqlite3.connect("data/chat_history.db"); conn.executescript(open("item.sql", encoding="utf-8").read()); conn.commit()'
  ```
  
- **直接写入 SQLite 数据库**（Python 3 版支持 `--db` 参数直接入库）：
  ```bash
  python3 tools/fetch_item.py --item <商品ID> --from-json resp.json --db data/chat_history.db
  ```

##### 4. 完整参数说明（`--help`）

| 参数 | Python 3 版 (`fetch_item.py`) | Go 版 (`fetch_item.go`) | 说明 |
| --- | --- | --- | --- |
| 商品 ID（必填） | `--item <ID>` 或位置参数 | `-item <ID>` 或位置参数 | 闲鱼商品 ID |
| 从 JSON 导入 | `--from-json <path>` | `-from-json <path>` | 支持完整 MTOP 响应或纯 `itemDO` JSON（与 `--template` 二选一） |
| 生成模板 | `--template` | `-template` | 输出最小可用 `itemDO` 模板 JSON（无需输入文件） |
| 导出 JSON | `--json <path>` | `-json <path>` | 将格式化后的 `itemDO` 写入指定 JSON 文件 |
| 导出 SQL | `--sql <path>` | `-sql <path>` | 将生成的 SQLite `UPSERT` 语句写入指定 `.sql` 文件 |
| 直接入库 | `--db <path>` | 不支持 | 直接写入指定 SQLite 数据库（表不存在时自动创建） |
| 查看帮助 | `-h` / `--help` | `-h` | 打印完整命令行帮助信息 |

## 🤝 参与贡献

欢迎通过 Issue 提交建议或 PR 贡献代码，请遵循 [贡献指南](https://contributing.md/)

## 🧸特别鸣谢
本项目参考了以下开源项目：

- [`XianYuApis`](https://github.com/cv-cat/XianYuApis)
- [`XianyuAutoAgent`](https://github.com/shaxiu/XianyuAutoAgent)

感谢 [`@CVcat`](https://github.com/cv-cat)、[`@shaxiu`](https://github.com/shaxiu) 的技术支持

## 🛡 注意事项

⚠️ 注意：**本项目仅供学习与交流，如有侵权联系作者删除。**

鉴于项目的特殊性，开发团队可能在任何时间**停止更新**或**删除项目**。

如需学习交流，请联系：[*原作者* coderxiu@qq.com](https://mailto:coderxiu@qq.com/)、[*二开* zihlu.wang@onixbyte.com](mailto://zihlu.wang@onixbyte.com)

## 📱交流群
欢迎加入项目交流群，交流技术、分享经验、互助学习。
<div align="center">
  <table>
    <tr>
      <td align="center"><strong>交流群26（已满200）</strong></td>
      <td align="center"><strong>交流群27（推荐加入）</strong></td>
    </tr>
    <tr>
      <td><img src="./images/wx_group26.png" width="300px" alt="交流群26"></td>
      <td><img src="./images/wx_group27.png" width="300px" alt="交流群27"></td>
    </tr>
  </table>
</div>

## 💼寻找机会

### [@Shaxiu](https://github.com/shaxiu)
**🔍寻求方向**：**AI产品经理** 

**📫 联系：** **email**:coderxiu@qq.com；**wx:** coderxiu

### [@CVcat](https://github.com/cv-cat)
**🔍寻求方向**：**研发工程师**（python、java、逆向、爬虫）

**📫 联系：** **email:** 992822653@qq.com；**wx:** CVZC15751076989

## ☕ 请喝咖啡
您的☕和⭐将助力项目持续更新：

![微信赞赏码](./images/wechat_pay.jpg)
![支付宝收款码](./images/alipay.jpg)

