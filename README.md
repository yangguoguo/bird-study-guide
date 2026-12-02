# 观鸟预习图鉴 · bird-study-guide

制作手机和电脑可浏览的交互式鸟种预习图鉴。首次使用先确定两个独立问题：**目的地鸟单怎么获取？是否需要筛选个人新种，已见清单怎么提供？** AI 会询问尚未明确的 API、账号及材料条件，引导选择可行方式；已说明的信息无需重复回答。

## 第一步：选择目的地鸟单来源

| 方式 | 如何获取 | 适用场景 |
| --- | --- | --- |
| eBird API（高级模式） | 查询指定鸟点最近30天鸟讯，可合并截图补充 | 希望自动查询近期 eBird 记录，且有可用 API |
| 截图／鸟单模式 | 读取中国观鸟记录中心等目的地截图或导出文件 | 已有想使用的鸟单材料；无论是否有 API、是否有 eBird 账号都可选择 |

两种方式可以混合。截图模式不要求 API 或账号，产出的照片、学习链接和预习交互与高级模式相同；范围与日期以实际输入为准，不自动代表最近30天或完整地区鸟单。

## 第二步：选择是否筛选“我的新种”

两种鸟单获取方式都可以搭配个人已见清单：

- 希望筛选新种：可授权读取已登录 eBird 账号的已见清单，也可提供个人已见导出、截图或已有快照。无需为了这一功能申请 API。
- 只想看完整图鉴，或暂时没有可用已见清单：展示输入鸟单中的全部鸟类，禁用“我的新种”；不影响其他功能。

API Key 本身不能读取个人 Life List；能登录账号也不代表已经取得清单，须成功读取并核对覆盖范围。账号中没有已见记录时不能据此判断个人新种；用户明确确认自己尚未见过任何鸟种的情况除外。部分已见截图只能证明其中的鸟已见，不能证明未列出的鸟都没见过。完整清单也以来源与日期为准，筛选结果称“候选新种”。

## 怎么开始

安装本目录后，可任选一种说法：

> 使用 $bird-study-guide，为我的目的地制作预习图鉴。我已有 eBird API，也可以登录账号获取已见清单，请引导我使用高级模式。

> 使用 $bird-study-guide，根据这些中国观鸟记录中心截图制作预习图鉴。请补齐 iNaturalist 鸟照和 eBird 物种链接。

无需安装其他 Skill。环境需能读取图片、联网以及运行 Python 3；高级模式还需要可用的 eBird API 查询工具或直接调用官方 API 的能力。本包提供制作指引与 HTML 构建脚本，并非自动登录、自动查询的一键应用。密钥放在本地环境变量或私有配置中，不要在聊天中发送密码或密钥。

## 输出与打开

生成独立 HTML 和 ZIP，含照片、分类排序、搜索、预习标记及进度导入导出。鸟名和主图进入 eBird 物种页；照片来自 iNaturalist 并保留署名、许可与来源。

iPhone 邮件或“文件”预览可能不运行 JavaScript，导致只有框架没有卡片。请使用支持本地 HTML 脚本的查看器；部分应用内置浏览器可运行，但兼容性与进度存储需实测。外部链接需要联网。标记保存在当前浏览器，请导出备份。

## 构建

AI 按 references/input-schema.md 整理 guide.json 后执行：

```bash
python3 scripts/build_guide.py /absolute/project/guide.json --output-dir /absolute/project/dist
```

默认下载并内嵌照片；--online-photos 生成更小的联网照片版。没有运行脚本的环境不能直接完成打包。

## 常见后续操作

补一份中国观鸟记录中心导出的鸟单（xlsx／csv），把 eBird 近期记录里没有的物种作为“观鸟记录中心补充”并入：

```bash
python3 scripts/import_birdreport.py guide.json 鸟种清单导出.xlsx --seen-codes inputs/seen-snapshot.json
python3 scripts/fetch_photos.py guide.json
```

嫌文件太大、要发给手机时，用降采样后的照片另出一版轻量图（数据和交互不变，预习标记互通）：

```bash
python3 scripts/shrink_photos.py guide.json --out-cache light-cache
python3 scripts/build_guide.py guide.json --output-dir dist-light --cache-dir light-cache --suffix 轻量版
```

照片按 URL 哈希缓存在 guide.json 同级的 `.bird-photo-cache/`，重建不再联网；本机若把域名解析到代理 fake-IP 导致下载失败，设置 `HTTPS_PROXY=http://127.0.0.1:<port>` 后重跑即可。要重新打包成本目录结构的 zip，运行 `scripts/package.sh`。

本仓库仅包含通用说明、页面模板与构建脚本，不含任何账号凭据或个人已见名单。图片不随 Skill 分发，使用者生成图鉴时按每张图片许可使用；默认用于个人非商业学习。分类、已见和截图日期存在不确定性时会明确标注，不承诺必见。
