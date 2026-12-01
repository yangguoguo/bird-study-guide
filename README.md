# 观鸟预习图鉴 · bird-study-guide

把目的地鸟单截图或导出文件，制作成手机和电脑可浏览的交互式鸟种图鉴。

## 最简单的使用方式

把本目录安装到支持 Skill 的 AI 工具中，提供鸟单截图，然后说：

> 使用 $bird-study-guide，根据这些中国观鸟记录中心截图制作预习图鉴，补齐 iNaturalist 鸟照和 eBird 物种链接。

提供个人已见清单后可筛选“我的新种”；没有就展示完整鸟单。截图流程不需要个人 eBird API Key 或其他 Skill。环境需能读取图片、联网及运行 Python 3。自动获取 eBird 近期记录属于可选增强，需另有可用数据访问方式。

## 输出与打开

生成独立 HTML 和 ZIP，含照片、分类排序、搜索、预习标记及进度导入导出。鸟名和主图进入 eBird 物种页；照片来自 iNaturalist 并保留署名、许可与来源。

iPhone 邮件或“文件”预览可能不运行 JavaScript，导致只有框架没有卡片。请使用支持本地 HTML 脚本的查看器；部分应用内置浏览器可运行，但兼容性与进度存储需实测。外部链接需要联网。标记保存在当前浏览器，请导出备份。

## 构建

AI 按 references/input-schema.md 整理 guide.json 后执行：

```bash
python3 scripts/build_guide.py /absolute/project/guide.json --output-dir /absolute/project/dist
```

默认下载并内嵌照片；--online-photos 生成更小的联网照片版。没有运行脚本的环境不能直接完成打包。

本仓库仅包含通用说明、页面模板与构建脚本，不含任何账号凭据或个人已见名单。图片不随 Skill 分发，使用者生成图鉴时按每张图片许可使用；默认用于个人非商业学习。分类、已见和截图日期存在不确定性时会明确标注，不承诺必见。
