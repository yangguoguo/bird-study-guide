# 数据获取与核对

首次交互先选择目的地鸟单来源，再确认是否需要个人新种筛选；询问尚未明确的 API 可用性与已见清单获取方式，沿用用户已明确的答案。两者互相独立，均不是截图制作的前提；两种模式可合并来源。具体提问见 SKILL.md。

## 模式一：eBird API 高级模式

优先复用本地已配置的 eBird API。若 plan-birdcation 可用，使用其 scripts/query_ebird.mjs 与私人资料约定；不可用时直接调用官方 v2 API。密钥仅由脚本从环境变量 EBIRD_API_KEY 或用户已有私有 .env 读取，不输出，不放进 URL、HTML 或 Skill。

- /v2/ref/hotspot/{region}?fmt=json：定位真实热点，核对名称及坐标；不要因为名字相近扩大范围。
- /v2/data/obs/{locId}/recent?back=30&sppLocale=zh_SIM&maxResults=10000：每热点近30天鸟种最近记录；返回的一条不是完整历史清单，也不等于出现频率。
- /v2/ref/taxonomy/ebird?fmt=json&locale=zh_SIM：当前官方中文分类；此处参数为 locale。保存 speciesCode、sciName、comName、category、taxonOrder、familyCode、familySciName。读取本地缓存时记录日期，遇代码不存在再刷新对应分类。

API 访问失败时说明缺失数据，并提供公开网页或截图路径；不把截图输入冒充 API 查询结果。

### 两种模式均可选：取得个人已见清单

API Key 不提供个人 Life List 访问能力。先确认用户是否能登录账号或提供已有导出／截图；在用户授权的已登录页面获取已见列表，或复用注明日期的本地快照。需要用户自行登录，不索取密码或 Cookie。只有 API、没有已见清单时继续生成完整图鉴，设 seenListAvailable=false；只有登录账号、没有 API 时采用截图或公开页面输入，仍可利用已见列表筛选新种。个人 eBird 页面优先使用用户指定浏览器，不擅自换到未登录的浏览器要求重登。按需使用浏览器 Skill。已见清单已有快照且用户未要求同步时不自动重登更新。

## 模式二：截图／鸟单模式（不要求 API 或账号）

1. 逐张读取截图的中文名、学名及编号，去重重叠页，保留转录审计。
2. 用公开 eBird 物种页核对学名、中文／英文名及 speciesCode；使用环境中已有网页搜索／浏览能力，不依赖某个额外 Skill。检索可用“学名 site:ebird.org/species”，再打开候选物种页核对。不能按学名自行推算代码。官方公开分类下载或已注明版本的分类表也可辅助；旧学名需验证同物异名或父种。
3. 构造已核验代码的 https://ebird.org/species/CODE?siteLanguage=zh_CN ，保留验证来源。地区没有近期 eBird 记录，也不影响该种详情链接与照片补齐。
4. 按下方照片规则获取可用实照，保留来源、作者和许可。eBird 详情链接与照片来源是两个字段，不要求来自同一站。
5. 无个人已见清单时设 seenListAvailable=false；不得借用制作者的个人清单。按官方分类序号排序；分类表无法取得时说明限制，不能捏造序号。只有无联网且无现成照片／分类资料等实际缺口才阻碍完整交付。

## 中国观鸟记录中心

用户截图和导出优先直接读取；不因提供截图而自动抓取整个网站。先列出文件并读取所有相关页，转录中文名和学名，保留连续编号对应审计。数字 ×N 的语义未确认前不当成个体数量、频次或出现概率。用户主动授权在线查询时，有 query-birdreport 则用其精确地点模式，遵守访问反馈和停止条件。

### 导出并入已有 eBird 鸟单

用户给了记录中心导出（xlsx／csv）时，用 `scripts/import_birdreport.py` 并入已生成的 guide.json，不要手工抄名单：

```bash
python3 scripts/import_birdreport.py guide.json 鸟种清单导出.xlsx --seen-codes inputs/seen-snapshot.json
python3 scripts/fetch_photos.py guide.json          # 补补充条目的照片
python3 scripts/build_guide.py guide.json --output-dir dist
```

- 只用导出里实际存在的物种，先按中文名精确匹配 eBird 当前分类，再按学名；都匹配不上就列进“未匹配（需人工核对）”，不猜代码、不用近似种顶替。
- 记录中心仍有并种／改名残留，脚本内置别名表（如“绿鹭”旧学名 *Butorides striata* 对应 eBird 绿鹭 *B. atricapilla*；“斑腰燕”已并入金腰燕）。遇到新差异补别名，不要在 guide.json 里直接改学名。
- 补充条目 `supplement: true`、`source` 标“观鸟记录中心补充”、`areas: []`（导出通常没有鸟点，只在“全部”出现）、`records: []`；导出里的数字放进 `taxonomyNote` 时写明是“记录次数”，不要说成个体数或出现概率。
- 导出没有逐条日期就不显示日期，也不把整个城市的记录冒充某公园的园内记录。

### 多热点与区域标签

同一地点同时存在“全园汇总热点”和若干分区热点时，汇总热点覆盖全部区域，**不单独做成一个区域**，否则它会与“全部”完全重复、筛选失去意义：只把分区热点写进 `regions`，汇总热点的物种仍进入图鉴（areas 只含真正记录到的分区）。

## 分类与已见

先按当前物种级学名准确匹配，再查官方同物异名或父种关系。常见的旧属变化也需留审计；不能永久硬编码某次分类表的结论。例：旧学名、中文名可能相同但代码和物种边界已变，不能只靠中文名字符串匹配。疑似同物异名但无足够证据时单列待核实，不随意排除或重复计数。

成功登录后仍须核实是否实际取得有记录、覆盖范围清楚的已见清单。无记录账号不自动视为用户实际已见集合为空；部分截图未列出的鸟保留待核实，不据此计算确定新种。用户只要完整图鉴时无需获取个人名单。

逐项审计包含 sourceFile/sourceIndex、sourceName、sourceScientific、matchedCode、matchedScientific、matchReason、seenResult。已见结果区分确定已见、未见候选、待核实。优先应用用户已见更正。个人快照仅作项目输入，最终网页只包含图鉴所需的 isNew 状态和来源日期，不含完整个人 Life List。

## 照片

默认组合为 **iNaturalist 许可实照 + eBird 物种学习链接**，无需先尝试 eBird／Macaulay Library 照片。若用户另外要求仅用特定来源，再核对该来源许可与可用性；公开可看不代表允许复制。iNaturalist 照片署名链接回实际照片页，主图和鸟名仍进入已核验的 eBird 物种页。


可复用已有同一代码且分类吻合的许可照片元数据。iNaturalist API /v1/taxa 按学名查询后精确核验 taxon.name；先 default_photo，缺许可或无图时 /v1/observations 按 taxon_id、quality_grade=research、photos=true、photo_license 筛选公开许可图。取原图比例的 medium 尺寸，不依 square 裁切。保留 URL、source、author、license、taxon。

抓取用 `scripts/fetch_photos.py guide.json`：精确学名查询、许可白名单、4 线程、每次请求后 0.85 秒全局限速、失败重试 3 次，结果直接写回 guide.json 的 photo 字段；它不会为鸟种编造或挑选近似种照片，抓不到就报错退出。

### 网络、缓存与重建

内嵌照片的 HTML 体积几乎全部来自图片，因此构建把下载结果按 `sha256(照片URL)` 存进 guide.json 同级的 `.bird-photo-cache/`：

- 缓存命中即不再联网，数据修正后重建不会重复下载；换机器可整目录拷走。
- 本机 DNS 常被代理工具接管为 fake-IP（解析到 198.18.x.x）导致 TLS 直接失败。此时设置 `HTTPS_PROXY=http://127.0.0.1:<port>` 后重跑；仍失败就先把照片放进缓存离线构建。
- 并发过高容易被图床断连，默认 `--workers 4`，不要盲目调大。

### 轻量版

要发给手机、嫌体积大时，把同批照片降采样后单独出一版，不改数据和交互：

```bash
python3 scripts/shrink_photos.py guide.json --out-cache light-cache
python3 scripts/build_guide.py guide.json --output-dir dist-light --cache-dir light-cache --suffix 轻量版
```

长边 560px、JPEG 质量 62 时体积约降到原来的四成；手机卡片实际显示宽度约 200px，2 倍屏也看不出差别，只是放大会糊。两版用同一个 guideId，同一浏览器里的预习标记互通。交付时说明哪份是轻量版、哪份用于放大看羽色。

当前项目若是个人非商业预习，可使用与此用途相容的 CC 照片并保留署名，含 NC／ND 时不要商业发布或改编图片。商业用途另审查许可。照片无法验证或无法打包时说明阻碍，不使用相似种顶替。
